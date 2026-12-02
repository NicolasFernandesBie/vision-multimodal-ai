"""Gera PDF de slides minimalista e evidências visuais a partir da avaliação executada."""
import json
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

from src.pipeline import Config, analyze, decode_image, error_map, png_bytes

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'

# Paleta minimalista neutra (alinhada à interface do aplicativo)
BG_CANVAS = HexColor('#FAFAFA')
BG_SURFACE = HexColor('#FFFFFF')
BG_SUBTLE = HexColor('#F4F4F5')
BORDER = HexColor('#E4E4E7')
INK_PRIMARY = HexColor('#18181B')
INK_SECONDARY = HexColor('#52525B')
INK_MUTED = HexColor('#71717A')


def _draw_chrome(pdf: canvas.Canvas, index: int, total: int, section: str, title: str):
    pdf.setFillColor(BG_CANVAS)
    pdf.rect(0, 0, 960, 540, stroke=0, fill=1)

    # Linha superior sutil
    pdf.setFillColor(INK_PRIMARY)
    pdf.rect(0, 536, 960, 4, stroke=0, fill=1)

    # Cabeçalho do slide
    pdf.setFillColor(INK_MUTED)
    pdf.setFont('Helvetica-Bold', 10)
    pdf.drawString(52, 498, section.upper())

    pdf.setFillColor(INK_PRIMARY)
    pdf.setFont('Helvetica-Bold', 28)
    pdf.drawString(52, 462, title)

    pdf.setStrokeColor(BORDER)
    pdf.setLineWidth(1)
    pdf.line(52, 444, 908, 444)

    # Rodapé
    pdf.setStrokeColor(BORDER)
    pdf.line(52, 46, 908, 46)
    pdf.setFillColor(INK_MUTED)
    pdf.setFont('Helvetica', 10)
    pdf.drawString(52, 26, 'ColorCount Studio  ·  Computação Gráfica  ·  Visão Computacional e Inteligência Multimodal')
    pdf.drawRightString(908, 26, f'{index:02d} / {total:02d}')


def _draw_bullets(pdf: canvas.Canvas, lines: list[str], top_y: float = 406, step: float = 48):
    for i, line in enumerate(lines):
        y = top_y - i * step
        pdf.setFillColor(BG_SURFACE)
        pdf.setStrokeColor(BORDER)
        pdf.setLineWidth(1)
        pdf.roundRect(52, y - 14, 856, 38, 6, stroke=1, fill=1)

        pdf.setFillColor(INK_PRIMARY)
        pdf.circle(72, y + 5, 3, stroke=0, fill=1)
        pdf.setFont('Helvetica', 15)
        pdf.drawString(88, y, line)


def _draw_cover(pdf: canvas.Canvas, total: int):
    pdf.setFillColor(BG_CANVAS)
    pdf.rect(0, 0, 960, 540, stroke=0, fill=1)
    pdf.setFillColor(INK_PRIMARY)
    pdf.rect(0, 534, 960, 6, stroke=0, fill=1)

    pdf.setFillColor(BG_SURFACE)
    pdf.setStrokeColor(BORDER)
    pdf.roundRect(52, 110, 856, 330, 10, stroke=1, fill=1)

    pdf.setFillColor(INK_MUTED)
    pdf.setFont('Helvetica-Bold', 11)
    pdf.drawString(88, 392, 'PROJETO FINAL  ·  COMPUTAÇÃO GRÁFICA')

    pdf.setFillColor(INK_PRIMARY)
    pdf.setFont('Helvetica-Bold', 40)
    pdf.drawString(88, 334, 'ColorCount Studio')

    pdf.setFillColor(INK_SECONDARY)
    pdf.setFont('Helvetica', 18)
    pdf.drawString(88, 294, 'Segmentação cromática, análise geométrica, rastreamento em tempo real')
    pdf.drawString(88, 268, 'e interpretação multimodal sob demanda.')

    pdf.setStrokeColor(BORDER)
    pdf.line(88, 234, 872, 234)

    pills = [
        'OpenCV + NumPy (local)',
        'K-Means Auto-Detect',
        'CLAHE + Watershed',
        'WebRTC + Trajetórias',
        'VLM Opcional (Gemini / OpenAI)',
    ]
    px = 88
    pdf.setFont('Helvetica-Bold', 10)
    for label in pills:
        w = pdf.stringWidth(label, 'Helvetica-Bold', 10) + 20
        pdf.setFillColor(BG_SUBTLE)
        pdf.setStrokeColor(BORDER)
        pdf.roundRect(px, 184, w, 24, 4, stroke=1, fill=1)
        pdf.setFillColor(INK_PRIMARY)
        pdf.drawString(px + 10, 192, label)
        px += w + 10

    pdf.setFillColor(INK_MUTED)
    pdf.setFont('Helvetica', 11)
    pdf.drawString(88, 138, 'Versão final  ·  Dezembro de 2026  ·  34 testes automatizados')
    pdf.drawRightString(908, 26, f'01 / {total:02d}')
    pdf.showPage()


def _draw_evidence_slide(pdf: canvas.Canvas, index: int, total: int, img_left: Path, img_right: Path):
    _draw_chrome(pdf, index, total, 'Representação gráfica', 'Evidência visual: segmentação, contornos e mapa de erros')

    cards = [
        (52, 'Detecção com contornos, caixas e badges', img_left),
        (492, 'Separação Watershed + mapa de erros (TP / FP / FN)', img_right),
    ]
    for x, caption, path in cards:
        pdf.setFillColor(BG_SURFACE)
        pdf.setStrokeColor(BORDER)
        pdf.roundRect(x, 78, 416, 344, 8, stroke=1, fill=1)
        pdf.setFillColor(INK_PRIMARY)
        pdf.setFont('Helvetica-Bold', 12)
        pdf.drawString(x + 16, 398, caption)
        pdf.drawImage(str(path), x + 16, 100, width=384, height=280, preserveAspectRatio=True, anchor='c')

    pdf.showPage()


def _draw_metrics_slide(pdf: canvas.Canvas, index: int, total: int, report: dict):
    _draw_chrome(pdf, index, total, 'Avaliação quantitativa', 'Comparativo medido: Padrão vs CLAHE + Watershed')

    pdf.setFillColor(BG_SURFACE)
    pdf.setStrokeColor(BORDER)
    pdf.roundRect(52, 118, 856, 304, 8, stroke=1, fill=1)

    headers = ['Cena sintética', 'Padrão (IoU)', 'Padrão (Cont.)', 'CLAHE+WS (IoU)', 'CLAHE+WS (Cont.)', 'Mediana (ms)']
    xs = [72, 265, 385, 515, 655, 795]

    pdf.setFillColor(BG_SUBTLE)
    pdf.rect(53, 382, 854, 39, stroke=0, fill=1)
    pdf.setFillColor(INK_PRIMARY)
    pdf.setFont('Helvetica-Bold', 12)
    for x, h in zip(xs, headers):
        pdf.drawString(x, 397, h)

    enhanced_by_case = {r['case']: r for r in report.get('cases_enhanced', [])}
    pdf.setFont('Helvetica', 13)
    for row_idx, base in enumerate(report['cases']):
        enh = enhanced_by_case.get(base['case'], base)
        y = 348 - row_idx * 44
        if row_idx > 0:
            pdf.setStrokeColor(BORDER)
            pdf.line(53, y + 26, 907, y + 26)

        vals = [
            base['case'],
            f"{base['iou']:.3f}",
            f"{base['detected_count']}/{base['expected_count']}",
            f"{enh['iou']:.3f}",
            f"{enh['detected_count']}/{enh['expected_count']}",
            f"{base['latency_median_ms']:.1f} → {enh['latency_median_ms']:.1f}",
        ]
        for col_idx, (x, val) in enumerate(zip(xs, vals)):
            pdf.setFillColor(INK_PRIMARY if col_idx in (0, 3, 4) else INK_SECONDARY)
            pdf.drawString(x, y, val)

    pdf.setFillColor(INK_MUTED)
    pdf.setFont('Helvetica', 11)
    pdf.drawString(52, 86, 'Mediana de 10 execuções após aquecimento (dados sintéticos controlados). CLAHE + Watershed corrige touching.png e dark.png (5/5 contagens exatas).')
    pdf.showPage()


def main():
    report = json.loads((DOCS / 'metrics.json').read_text())

    # Gera evidências atualizadas com a versão final da pipeline
    baseline_rgb = decode_image((ROOT / 'data_samples/baseline.png').read_bytes())
    baseline_res = analyze(baseline_rgb, Config())
    (DOCS / 'resultado_exemplo.png').write_bytes(png_bytes(baseline_res['overlay']))

    touching_rgb = decode_image((ROOT / 'data_samples/touching.png').read_bytes())
    touching_ref = decode_image((ROOT / 'data_samples/touching_mask.png').read_bytes())[:, :, 0]
    touching_res = analyze(touching_rgb, Config(separate_touching=True))
    emap = error_map(touching_rgb, touching_res['mask'], touching_ref)
    (DOCS / 'resultado_watershed_erro.png').write_bytes(png_bytes(emap))

    text_slides = [
        ('Contexto', 'Problema, usuário e escopo', [
            'Usuário: pessoa que precisa inspecionar e contar objetos coloridos sobre uma bancada.',
            'Entradas reais: upload de imagem (JPEG/PNG/WebP), foto e vídeo ao vivo via WebRTC.',
            'Saídas verificáveis: máscara, contornos, caixas, centróides, formas geométricas e contagem.',
            'Núcleo determinístico em OpenCV; VLM atua apenas como camada opcional de interpretação.',
        ]),
        ('Arquitetura', 'Fluxo de dados e modularidade', [
            'Aquisição (app.py / live_camera.py): validação de formato, tamanho (25 MB / 20 MP) e EXIF.',
            'Pré-processamento (src/pipeline.py): escala proporcional, Gamma+CLAHE e filtro gaussiano.',
            'Análise visual: HSV circular, K-Means Auto-Detect (local), morfologia e Watershed.',
            'Representação e métricas: contornos, ROI, espectro HSV, mapa de erros e benchmark.',
            'Camada multimodal (src/vlm.py / src/ui.py): envio explícito com consentimento e revisão humana.',
        ]),
        ('Processamento de imagens', 'Operações e justificativas', [
            'Escala proporcional (INTER_AREA): limita custo computacional sem distorcer proporções.',
            'Gamma + CLAHE no canal V (HSV): recupera objetos em baixa iluminação sem deslocar matiz.',
            'Suavização gaussiana: atenua ruído de captura antes da classificação cromática.',
            'Abertura e fechamento morfológicos: removem pontos isolados e fecham pequenas lacunas.',
            'Todas as etapas intermediárias são inspecionáveis lado a lado na aba Pipeline.',
        ]),
        ('Visão computacional', 'Segmentação, K-Means, Watershed e geometria', [
            'Limiarização HSV circular: trata corretamente a transição do vermelho entre 179 e 0.',
            'Auto-detecção local (K-Means): agrupa cores dominantes em (cos 2h, sin 2h) sem usar API.',
            'Separação Watershed: transformada de distância + picos locais separam objetos encostados.',
            'Análise de contornos: mede perímetro, circularidade (4πA/P²), solidez e classifica formas.',
        ]),
        ('Computação Gráfica', 'Elementos gráficos implementados', [
            'Mapeamento de coordenadas (sx = W/w, sy = H/h) e área estimada na resolução original.',
            'Composição alfa (máscara translúcida), contornos anti-aliased, caixas, centróides e badges.',
            'Seleção e recorte de Região de Interesse (ROI) com ficha geométrica individual.',
            'Mapa visual de erros (TP verde, FP vermelho, FN azul) e histograma de matiz HSV.',
            'Rastreamento temporal na câmera ao vivo com suavização EMA e desenho de trajetórias.',
        ]),
        ('__EVIDENCE__', '', []),
        ('Interface e usabilidade', 'Interação minimalista e tratamento de falhas', [
            'Visual neutro de estúdio para não competir com a percepção das cores analisadas.',
            'Barra de entrada em destaque: Demonstração, Arquivo (upload) e Câmera (ao vivo / foto).',
            'Chips clicáveis de cores detectadas localmente + modo Auto (todas as cores).',
            'Validação robusta para arquivos corrompidos, câmera indisponível e ausência de regiões.',
            'Exportação completa em JSON (parâmetros, geometria e sessão VLM) e imagens PNG.',
        ]),
        ('__METRICS__', '', []),
        ('Inteligência multimodal', 'Integração VLM, privacidade e avaliação humana', [
            'Suporte a Gemini (padrão) e OpenAI com saída estruturada validada por JSON Schema.',
            'Envio manual mediante consentimento; atalhos de perguntas agilizam a demonstração.',
            'Chaves mantidas no servidor (.streamlit/secrets.toml), nunca expostas no relatório.',
            'Rubrica humana integrada: correta, incompleta, incorreta ou alucinada, com justificativa.',
        ]),
        ('Limitações e análise', 'Trade-offs e cuidados metodológicos', [
            'Fundo da mesma cor do objeto, reflexos intensos e oclusão ainda degradam a segmentação.',
            'CLAHE + Watershed elevam a latência (~26 ms → ~50 ms), mantendo uso interativo fluido.',
            'Métricas em cenas sintéticas validam a pipeline, mas não substituem testes em fotos reais.',
            'Respostas do VLM são interpretações sujeitas a alucinação e exigem conferência humana.',
        ]),
        ('Reprodução e créditos', 'Execução, testes e autoria', [
            'Executar app: .venv/bin/python -m streamlit run app.py',
            'Avaliar métricas: .venv/bin/python -m scripts.evaluate   |   Testes: .venv/bin/pytest -q (34 passed)',
            'Bibliotecas: OpenCV, NumPy, Pillow, Streamlit, streamlit-webrtc, PyAV, pytest e ReportLab.',
            'Desenvolvimento assistido por IA (Codex e Antigravity), com validação automatizada e revisão.',
            'Dados sintéticos gerados programaticamente; uso de fotos reais exige autorização.',
        ]),
    ]

    total = 1 + len(text_slides)
    pdf = canvas.Canvas(str(DOCS / 'apresentacao.pdf'), pagesize=(960, 540))
    pdf.setTitle('ColorCount Studio — Projeto Final de Computação Gráfica')

    _draw_cover(pdf, total)
    for idx, (section, title, lines) in enumerate(text_slides, start=2):
        if section == '__EVIDENCE__':
            _draw_evidence_slide(pdf, idx, total, DOCS / 'resultado_exemplo.png', DOCS / 'resultado_watershed_erro.png')
        elif section == '__METRICS__':
            _draw_metrics_slide(pdf, idx, total, report)
        else:
            _draw_chrome(pdf, idx, total, section, title)
            _draw_bullets(pdf, lines)
            pdf.showPage()

    pdf.save()
    print(DOCS / 'apresentacao.pdf')


if __name__ == '__main__':
    main()
