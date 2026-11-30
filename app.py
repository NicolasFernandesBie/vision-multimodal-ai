"""Execute: python -m streamlit run app.py"""
import json
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
from src.pipeline import (Config, analyze, analyze_multicolor, crop_region,
                          decode_image, detect_dominant_colors, error_map,
                          hue_histogram, png_bytes, segmentation_metrics)
from src.ui import render_assistant, render_vlm_evaluation, vlm_export

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='ColorCount Studio', page_icon='▪', layout='wide')
st.html('<style>' + (ROOT / 'assets/style.css').read_text() + '</style>')

COLOR_PRESETS = {
    'Verde': (60, '#16A34A'),
    'Ciano': (90, '#06B6D4'),
    'Azul': (120, '#2563EB'),
    'Amarelo': (30, '#EAB308'),
    'Vermelho': (0, '#DC2626'),
    'Laranja': (15, '#EA580C'),
    'Roxo': (145, '#9333EA'),
}

def _select_auto_all():
    st.session_state['color_mode'] = 'Auto (todas as cores)'


def _select_detected_color(hex_color: str):
    st.session_state['color_mode'] = 'Personalizada'
    st.session_state['picked_color'] = hex_color


with st.sidebar:
    st.html('<div class="sidebar-brand"><div class="sidebar-brand-title">ColorCount</div><div class="sidebar-brand-sub">Ajustes de detecção</div></div>')
    color = st.selectbox('Cor alvo', [*COLOR_PRESETS.keys(), 'Auto (todas as cores)', 'Personalizada'], key='color_mode')
    if color == 'Personalizada':
        selected_hex = st.color_picker('Selecionar cor', '#35B9C6', key='picked_color')
        picked = np.array([[[int(selected_hex[i:i+2], 16) for i in (1, 3, 5)]]], dtype=np.uint8)
        hue = int(cv2.cvtColor(picked, cv2.COLOR_RGB2HSV)[0, 0, 0])
        swatch_hex = selected_hex
    elif color == 'Auto (todas as cores)':
        hue, swatch_hex = 60, '#18181B'
    else:
        hue, swatch_hex = COLOR_PRESETS[color]
    if color == 'Auto (todas as cores)':
        st.html('<div class="color-pill"><span class="color-swatch" style="background:conic-gradient(#DC2626,#EAB308,#16A34A,#06B6D4,#2563EB,#9333EA,#DC2626);"></span><span>Auto · K-Means local</span></div>')
    else:
        st.html(f'<div class="color-pill"><span class="color-swatch" style="background:{swatch_hex};"></span><span>{color} · matiz {hue}</span></div>')
    tolerance = st.slider('Tolerância', 0, 90, 20, help='Maior tolerância inclui tons vizinhos; menor separa cores próximas.')
    min_area = st.number_input('Área mínima (px)', 1, 20_000_000, 150, 50, help='Ignora regiões menores que este valor em pixels originais.')
    use_clahe = st.toggle('Normalizar iluminação (CLAHE)', value=False, key='use_clahe',
                          help='Correção gama + CLAHE no canal V (HSV) para recuperar objetos em cenas escuras.')
    use_watershed = st.toggle('Separar encostados (Watershed)', value=False, key='use_watershed',
                              help='Transformada de distância + Watershed para separar objetos em contato.')
    with st.expander('Ajustes avançados'):
        saturation = st.slider('Saturação mínima', 0, 255, 80)
        value = st.slider('Brilho mínimo', 0, 255, 50)
        alpha = st.slider('Opacidade da máscara', 0., 1., .35)
        max_side = st.select_slider('Resolução de trabalho', [320, 640, 1000, 1600], value=1000)
        blur = st.select_slider('Suavização', [1, 3, 5, 7, 9], value=5)
        morphology = st.select_slider('Morfologia', [1, 3, 5, 7, 9], value=3)

config = Config(hue, tolerance, saturation, value, int(min_area), max_side, blur, morphology,
                alpha, clahe=use_clahe, separate_touching=use_watershed)

st.html('<div class="app-title">ColorCount Studio</div>')

with st.container(border=True, key='card_source'):
    src_l, src_r = st.columns([1.15, 1.85], vertical_alignment='center')
    with src_l:
        source = st.radio('Fonte da imagem', ['Demonstração', 'Arquivo', 'Câmera'], horizontal=True)
    if source != 'Câmera' and 'live_camera_state' in st.session_state:
        st.session_state['live_camera_state'].stop()
        st.session_state.pop('live_snapshot', None)

    manifest = json.loads((ROOT / 'data_samples/manifest.json').read_text())
    payload, sample = None, None
    if source == 'Demonstração':
        with src_r:
            choice = st.selectbox('Cena demonstrativa', range(len(manifest)), format_func=lambda i: manifest[i]['title'], key='sample')
        sample = manifest[choice]
        payload = (ROOT / 'data_samples' / sample['image']).read_bytes()
    elif source == 'Arquivo':
        with src_r:
            upload = st.file_uploader('Enviar imagem personalizada', type=['jpg', 'jpeg', 'png', 'webp'], help='JPEG, PNG ou WebP · até 25 MB.')
        if upload:
            payload = upload.getvalue()
    else:
        with src_r:
            camera_mode = st.radio('Modo da câmera', ['Vídeo ao vivo', 'Foto'], horizontal=True, key='camera_mode')
        if camera_mode == 'Vídeo ao vivo':
            from src.live_camera import render_live_camera
            payload = render_live_camera(config)
        else:
            if 'live_camera_state' in st.session_state:
                st.session_state['live_camera_state'].stop()
            st.session_state.pop('live_snapshot', None)
            shot = st.camera_input('Capturar foto pela câmera')
            if shot:
                payload = shot.getvalue()

if payload is None:
    with st.container(border=True, key='card_empty'):
        st.markdown('**Nenhuma imagem selecionada**')
        st.caption('Envie um arquivo, capture um quadro ou selecione Demonstração acima.')
    st.stop()

try:
    rgb = decode_image(payload)
    detected_colors = detect_dominant_colors(rgb, min_saturation=config.saturation, min_value=config.value)
    result = analyze_multicolor(rgb, config) if color == 'Auto (todas as cores)' else analyze(rgb, config)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

cols = st.columns(4)
cols[0].metric('Regiões', len(result['objects']), help='Componentes detectados na cor selecionada.')
cols[1].metric('Tempo local', f"{result['latency_ms']:.1f} ms", help='Apenas processamento OpenCV, sem interface ou IA.')
cols[2].metric('Área coberta', f"{(result['mask'] > 0).mean():.1%}")
avg_circ = (sum(o['circularidade'] for o in result['objects']) / len(result['objects'])) if result['objects'] else 0.0
cols[3].metric('Circularidade média', f'{avg_circ:.2f}' if result['objects'] else '—',
               help='4π·Área / Perímetro² (1.00 = círculo perfeito).')

if not result['objects']:
    st.warning(f'Nenhuma região em {color.lower()}. Tente outra cor, ative CLAHE ou ajuste a tolerância.')

workspace, stages, evaluation, export = st.tabs(['Inspeção', 'Pipeline', 'Avaliação', 'Exportar'])

with workspace:
    visual, assistant = st.columns([1.45, 1], gap='medium')
    with visual:
        with st.container(border=True, key='card_visual'):
            view_options = ['Resultado', 'Original', 'Lado a lado']
            if result['distance_map'] is not None:
                view_options.append('Distância')
            bar_l, bar_r = st.columns([0.9, 1.5], vertical_alignment='center')
            with bar_l:
                st.markdown('**Resultado visual**')
            with bar_r:
                mode = st.segmented_control('Visualização', view_options, default='Resultado', key='image_view', label_visibility='collapsed')
            if mode == 'Lado a lado':
                a, b = st.columns(2)
                a.image(rgb, caption='Original', width='stretch')
                b.image(result['overlay'], caption='Resultado', width='stretch')
            elif mode == 'Distância' and result['distance_map'] is not None:
                st.image(result['distance_map'], width='stretch')
            else:
                st.image(rgb if mode == 'Original' else result['overlay'], width='stretch')
            if detected_colors:
                swatches_html = ''.join(
                    f'<span class="legend-item"><span class="legend-dot" style="background:{c["hex"]};"></span>{c["nome"]} {c["percentual"]:.0f}%</span>'
                    for c in detected_colors
                )
                st.html(f'<div class="legend-bar"><div class="legend-items"><span class="legend-meta">Cores na foto (local):</span>{swatches_html}</div></div>')
                chip_cols = st.columns(len(detected_colors) + 1)
                chip_cols[0].button('Auto (todas)', key='auto_all_btn', on_click=_select_auto_all, width='stretch')
                for idx, item in enumerate(detected_colors):
                    chip_cols[idx + 1].button(
                        f"{item['nome']} · {item['percentual']:.0f}%",
                        key=f"auto_color_{idx}_{item['hex']}",
                        on_click=_select_detected_color,
                        args=(item['hex'],),
                        width='stretch',
                    )
            st.html(
                '<div class="legend-bar">'
                '<div class="legend-items">'
                '<span class="legend-item"><span class="legend-dot" style="background:#06B6D4;"></span>Máscara e contorno</span>'
                '<span class="legend-item"><span class="legend-dot" style="background:#EAB308;"></span>Caixa</span>'
                '<span class="legend-item"><span class="legend-dot" style="background:#EC4899;"></span>Centro</span>'
                '</div>'
                f'<span class="legend-meta">{rgb.shape[1]} × {rgb.shape[0]} px</span>'
                '</div>'
            )
            with st.expander(f"Inspetor de regiões e ROI ({len(result['objects'])})"):
                if result['objects']:
                    pick = st.selectbox(
                        'Recortar região (ROI)',
                        range(len(result['objects'])),
                        format_func=lambda i: f"#{result['objects'][i]['id']} · {result['objects'][i]['forma']} ({result['objects'][i]['area_estimada_px']:.0f} px)",
                        key='roi_pick',
                    )
                    selected_obj = result['objects'][pick]
                    roi_img, roi_info = st.columns([1, 1.4], vertical_alignment='center')
                    with roi_img:
                        st.image(crop_region(result['overlay'], selected_obj), width='stretch')
                    with roi_info:
                        st.dataframe([
                            {'Propriedade': 'Forma', 'Valor': selected_obj['forma']},
                            {'Propriedade': 'Área (px²)', 'Valor': f"{selected_obj['area_estimada_px']:.1f}"},
                            {'Propriedade': 'Perímetro (px)', 'Valor': f"{selected_obj['perimetro_px']:.1f}"},
                            {'Propriedade': 'Circularidade', 'Valor': f"{selected_obj['circularidade']:.2f}"},
                            {'Propriedade': 'Solidez', 'Valor': f"{selected_obj['solidez']:.2f}"},
                        ], hide_index=True, width='stretch')
                    st.dataframe(result['objects'], hide_index=True, width='stretch')
                else:
                    st.caption('Nenhuma região detectada.')
            with st.expander('Espectro de matiz (HSV)'):
                hist = hue_histogram(rgb)
                st.bar_chart(hist, x='matiz', y='percentual', height=160)
    with assistant:
        with st.container(border=True, key='card_assistant'):
            render_assistant(rgb, result, config, ROOT)

with stages:
    descriptions = [('resized', 'Escala', 'Ajusta a resolução mantendo a proporção.')]
    if config.clahe:
        descriptions.append(('enhanced', 'Iluminação (Gamma + CLAHE)', 'Correção gama e equalização adaptativa no canal V (HSV).'))
    descriptions.extend([
        ('blurred', 'Suavização', 'Filtro gaussiano para reduzir ruído.'),
        ('threshold', 'Limiar HSV', 'Seleção por matiz circular, saturação e brilho.'),
        ('cleaned', 'Morfologia', 'Abertura remove ruído; fechamento une lacunas.'),
    ])
    if result['distance_map'] is not None:
        descriptions.append(('distance_map', 'Distância + Watershed', 'Transformada euclidiana usada para separar objetos encostados.'))
    descriptions.append(('mask', 'Máscara final', 'Componentes filtrados por área na resolução original.'))

    for offset in range(0, len(descriptions), 2):
        for col, (idx, (key, title, description)) in zip(
            st.columns(2, gap='medium'),
            enumerate(descriptions[offset:offset+2], start=offset + 1),
        ):
            with col:
                with st.container(border=True, key=f'card_stage_{idx:02d}'):
                    st.html(f'<div class="stage-head"><span class="stage-num">{idx:02d}</span><span class="stage-title">{title}</span></div>')
                    st.caption(description)
                    st.image(result[key], width='stretch')

with evaluation:
    if sample and sample.get('mask'):
        reference = decode_image((ROOT / 'data_samples' / sample['mask']).read_bytes())[:, :, 0]
        scores = segmentation_metrics(result['mask'], reference)
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric('IoU', f"{scores['iou']:.3f}", help='Interseção sobre união (1.0 = perfeito).')
        m2.metric('Dice', f"{scores['dice']:.3f}", help='2 × interseção / soma das áreas.')
        m3.metric('Precisão', f"{scores['precision']:.3f}", help='Pixels corretamente positivos entre os preditos.')
        m4.metric('Recall', f"{scores['recall']:.3f}", help='Pixels recuperados da máscara de referência.')
        m5.metric('Erro contagem', abs(len(result['objects']) - sample['expected_count']),
                  help=f"Esperado: {sample['expected_count']}.")

        map_col, ref_col = st.columns(2, gap='medium')
        with map_col:
            with st.container(border=True, key='card_errormap'):
                st.markdown('**Mapa de erros (TP / FP / FN)**')
                st.image(error_map(rgb, result['mask'], reference), width='stretch')
                st.html(
                    '<div class="legend-bar"><div class="legend-items">'
                    '<span class="legend-item"><span class="legend-dot" style="background:#22C55E;"></span>Acerto (TP)</span>'
                    '<span class="legend-item"><span class="legend-dot" style="background:#EF4444;"></span>Falso + (FP)</span>'
                    '<span class="legend-item"><span class="legend-dot" style="background:#3B82F6;"></span>Falso − (FN)</span>'
                    '</div></div>'
                )
        with ref_col:
            with st.container(border=True, key='card_refmask'):
                st.markdown('**Máscara de referência**')
                st.image(reference, width='stretch')
    else:
        st.info('Sem máscara de referência para esta imagem.')

    with st.expander('Benchmark nas 5 cenas sintéticas'):
        if st.button('Executar benchmark com a configuração atual', key='run_benchmark'):
            rows = []
            for item in manifest:
                img = decode_image((ROOT / 'data_samples' / item['image']).read_bytes())
                ref = decode_image((ROOT / 'data_samples' / item['mask']).read_bytes())[:, :, 0]
                res = analyze(img, config)
                sc = segmentation_metrics(res['mask'], ref)
                rows.append({
                    'Cena': item['title'],
                    'Detectado': len(res['objects']),
                    'Esperado': item['expected_count'],
                    'IoU': round(sc['iou'], 3),
                    'Dice': round(sc['dice'], 3),
                    'Latência (ms)': round(res['latency_ms'], 1),
                })
            st.session_state['benchmark_rows'] = rows
        if st.session_state.get('benchmark_rows'):
            st.dataframe(st.session_state['benchmark_rows'], hide_index=True, width='stretch')

    st.divider()
    render_vlm_evaluation()

with export:
    report = {'application': 'ColorCount Studio', 'config': asdict(config), 'objects': result['objects'],
              'latency_ms': result['latency_ms'], 'original_size': result['original_size'],
              'scale_xy': result['scale_xy'], 'vlm_session': vlm_export(),
              'input_source': source, 'camera_frame': ({'captured_at_utc': st.session_state['live_snapshot']['captured_at_utc']}
                  if source == 'Câmera' and st.session_state.get('live_snapshot') else None)}
    a, b, c = st.columns(3)
    a.download_button('Relatório (JSON)', json.dumps(report, ensure_ascii=False, indent=2), 'colorcount-relatorio.json', 'application/json', width='stretch')
    b.download_button('Resultado (PNG)', png_bytes(result['overlay']), 'colorcount-resultado.png', 'image/png', width='stretch')
    c.download_button('Máscara (PNG)', png_bytes(result['mask']), 'colorcount-mascara.png', 'image/png', width='stretch')
    st.caption('Exporta parâmetros, medições geométricas e até 10 respostas da sessão (sem chaves de API).')
    with st.expander('Ver JSON'):
        st.json(report)
