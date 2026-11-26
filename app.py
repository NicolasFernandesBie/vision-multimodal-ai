"""Execute: python -m streamlit run app.py"""
import json
from dataclasses import asdict
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
from src.pipeline import Config, analyze, decode_image, png_bytes, quality
from src.ui import render_assistant, render_vlm_evaluation, vlm_export

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='ColorCount Studio • Análise visual', page_icon='◉', layout='wide')
st.html('<style>' + (ROOT / 'assets/style.css').read_text() + '</style>')
st.html('''<div class="hero"><div class="eyebrow">ColorCount Studio / Visão computacional + IA</div>
<h1>Da imagem à evidência.</h1><p>Explore regiões de cor, confira cada etapa do processamento e use a inteligência multimodal para interpretar o que está vendo.</p></div>''')

with st.sidebar:
    st.title('◉ ColorCount')
    st.caption('STUDIO · INSPEÇÃO VISUAL')
    st.divider()
    st.subheader('01 / Entrada')
    source = st.radio('Fonte da imagem', ['Demonstração', 'Arquivo', 'Câmera'])
    st.subheader('02 / Segmentação')
    color = st.selectbox('Cor de referência', ['Verde', 'Ciano', 'Azul', 'Amarelo', 'Vermelho', 'Laranja', 'Roxo', 'Personalizada'], key='color_mode')
    preset = {'Verde': 60, 'Ciano': 90, 'Vermelho': 0, 'Azul': 120, 'Amarelo': 30, 'Laranja': 15, 'Roxo': 145}
    if color == 'Personalizada':
        selected_hex = st.color_picker('Escolha a cor do objeto', '#35B9C6', key='picked_color')
        picked = np.array([[[int(selected_hex[i:i+2], 16) for i in (1, 3, 5)]]], dtype=np.uint8)
        hue = int(cv2.cvtColor(picked, cv2.COLOR_RGB2HSV)[0, 0, 0])
        st.caption(f'Matiz selecionado: {hue}/179. Tons de cinza não possuem matiz confiável.')
    else:
        hue = preset[color]
    tolerance = st.slider('Tolerância de cor', 0, 90, 20, help='Aumentar inclui cores vizinhas. Reduzir ajuda a separar tons semelhantes.')
    min_area = st.number_input('Área mínima (pixels originais)', 1, 20_000_000, 150, 50)
    with st.expander('Iluminação e processamento'):
        saturation = st.slider('Saturação mínima', 0, 255, 80)
        value = st.slider('Brilho mínimo', 0, 255, 50)
        max_side = st.select_slider('Maior lado de processamento', [320, 640, 1000, 1600], value=1000)
        blur = st.select_slider('Suavização gaussiana', [1, 3, 5, 7, 9], value=5)
        morphology = st.select_slider('Kernel morfológico', [1, 3, 5, 7, 9], value=3)
    with st.expander('Visualização'):
        alpha = st.slider('Opacidade da máscara', 0., 1., .35)
    st.divider()
    st.caption('OpenCV processa localmente. A IA só recebe imagens quando você solicita uma análise.')

config = Config(hue, tolerance, saturation, value, int(min_area), max_side, blur, morphology, alpha)
if source != 'Câmera' and 'live_camera_state' in st.session_state:
    st.session_state['live_camera_state'].stop()
    st.session_state.pop('live_snapshot', None)

payload, sample = None, None
if source == 'Demonstração':
    manifest = json.loads((ROOT / 'data_samples/manifest.json').read_text())
    choice = st.selectbox('Caso demonstrativo', range(len(manifest)), format_func=lambda i: manifest[i]['title'], key='sample')
    sample = manifest[choice]
    payload = (ROOT / 'data_samples' / sample['image']).read_bytes()
    st.caption(sample['description'])
elif source == 'Arquivo':
    upload = st.file_uploader('Adicione uma imagem para investigar', type=['jpg', 'jpeg', 'png', 'webp'], help='JPEG, PNG ou WebP · até 25 MB e 20 milhões de pixels.')
    if upload:
        payload = upload.getvalue()
else:
    camera_mode = st.radio('Modo da câmera', ['Vídeo ao vivo', 'Foto'], horizontal=True, key='camera_mode')
    if camera_mode == 'Vídeo ao vivo':
        from src.live_camera import render_live_camera
        payload = render_live_camera(config)
    else:
        if 'live_camera_state' in st.session_state:
            st.session_state['live_camera_state'].stop()
        st.session_state.pop('live_snapshot', None)
        shot = st.camera_input('Capturar uma imagem')
        if shot:
            payload = shot.getvalue()
if payload is None:
    with st.container(border=True):
        st.subheader('Seu espaço de análise está pronto')
        st.write('Adicione uma imagem ou escolha uma demonstração para começar.')
        st.caption('1. Escolha a entrada  →  2. Ajuste a segmentação  →  3. Investigue com IA')
    st.stop()
try:
    rgb = decode_image(payload)
    result = analyze(rgb, config)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

cols = st.columns(3)
cols[0].metric('Regiões da cor selecionada', len(result['objects']))
cols[1].metric('Processamento local', f"{result['latency_ms']:.1f} ms")
cols[2].metric('Área selecionada', f"{(result['mask'] > 0).mean():.1%}")
st.caption('Regiões são componentes conectados por cor. O tempo não inclui leitura, interface ou chamadas de IA.')
if not result['objects']:
    st.warning(f'Nenhuma região encontrada para {color.lower()}. Isso não significa que a imagem esteja vazia. Experimente outra cor, aumente a tolerância ou reduza a área mínima.')

workspace, stages, evaluation, export = st.tabs(['Workspace', 'Pipeline visual', 'Avaliação', 'Relatório'])
with workspace:
    visual, assistant = st.columns([1.45, 1], gap='large')
    with visual:
        st.subheader('Inspeção da imagem')
        mode = st.segmented_control('Visualização', ['Resultado', 'Original', 'Lado a lado'], default='Resultado', key='image_view')
        if mode == 'Lado a lado':
            a, b = st.columns(2)
            a.image(rgb, caption='Original', width='stretch')
            b.image(result['overlay'], caption='Resultado', width='stretch')
        else:
            st.image(rgb if mode == 'Original' else result['overlay'], width='stretch')
        st.caption('Ciano: máscara · amarelo: caixa e ID · magenta: centro')
        st.caption(f"{rgb.shape[1]} × {rgb.shape[0]} px · alvo: {color.lower()} · objetos encostados podem formar uma só região")
        with st.expander('Regiões e coordenadas'):
            if result['objects']:
                st.dataframe(result['objects'], hide_index=True, width='stretch')
            else:
                st.write('Nenhuma região atende aos parâmetros atuais.')
    with assistant:
        with st.container(border=True):
            render_assistant(rgb, result, config, ROOT)
with stages:
    st.subheader('Uma análise que você pode conferir')
    descriptions = [
        ('resized', '01 / Escala proporcional', 'Limita a resolução de trabalho sem distorcer a proporção da imagem.'),
        ('blurred', '02 / Suavização gaussiana', 'Reduz pequenas variações e ruído antes de classificar os pixels.'),
        ('threshold', '03 / HSV e limiarização', 'Seleciona pixels por matiz, saturação e brilho.'),
        ('cleaned', '04 / Morfologia', 'Abertura remove pontos isolados; fechamento une pequenas lacunas.'),
        ('mask', '05 / Área e coordenadas originais', 'Filtra componentes pequenos e reconstrói a máscara na resolução original.')]
    for offset in range(0, len(descriptions), 2):
        for col, (key, title, description) in zip(st.columns(2), descriptions[offset:offset+2]):
            with col:
                st.markdown(f'**{title}**')
                st.caption(description)
                st.image(result[key], width='stretch')
with evaluation:
    st.subheader('Qualidade da segmentação')
    st.caption('IoU = interseção / união. Dice = duas vezes a interseção / soma das áreas. 1 indica concordância perfeita.')
    if sample and sample.get('mask'):
        reference = decode_image((ROOT / 'data_samples' / sample['mask']).read_bytes())[:, :, 0]
        scores = quality(result['mask'], reference)
        a, b, c = st.columns(3)
        a.metric('IoU', f"{scores['iou']:.3f}")
        b.metric('Dice', f"{scores['dice']:.3f}")
        c.metric('Erro absoluto de contagem', abs(len(result['objects']) - sample['expected_count']))
        st.caption('A referência inclui todos os objetos verdes. Alterar a cor selecionada não altera essa referência. Dados sintéticos não estimam qualidade em fotografias reais.')
        with st.expander('Ver máscara de referência'):
            st.image(reference, width='stretch')
    else:
        st.info('Esta imagem não possui referência anotada. A contagem e o tempo estão disponíveis, mas não é possível afirmar a acurácia.')
    st.divider()
    render_vlm_evaluation()
with export:
    st.subheader('Leve as evidências com você')
    report = {'application': 'ColorCount Studio', 'config': asdict(config), 'objects': result['objects'],
              'latency_ms': result['latency_ms'], 'original_size': result['original_size'],
              'scale_xy': result['scale_xy'], 'vlm_session': vlm_export(),
              'input_source': source, 'camera_frame': ({'captured_at_utc': st.session_state['live_snapshot']['captured_at_utc']}
                  if source == 'Câmera' and st.session_state.get('live_snapshot') else None)}
    a, b, c = st.columns(3)
    a.download_button('Relatório completo · JSON', json.dumps(report, ensure_ascii=False, indent=2), 'colorcount-relatorio.json', 'application/json', width='stretch')
    b.download_button('Imagem anotada · PNG', png_bytes(result['overlay']), 'colorcount-resultado.png', 'image/png', width='stretch')
    c.download_button('Máscara · PNG', png_bytes(result['mask']), 'colorcount-mascara.png', 'image/png', width='stretch')
    st.caption('Inclui parâmetros, medições, prompts, respostas, uso informado pelo provedor e avaliações humanas. Até 10 respostas por sessão; exporte antes de fechar a página. Chaves de API não são incluídas.')
    with st.expander('Inspecionar relatório'):
        st.json(report)
st.html('<div class="footer">ColorCount Studio · Evidência visual + interpretação multimodal · Projeto de Computação Gráfica</div>')
