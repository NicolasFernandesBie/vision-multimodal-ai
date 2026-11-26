"""Gera PDF de slides e evidência visual a partir da avaliação executada."""
import json
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from src.pipeline import Config, analyze, decode_image, png_bytes

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'


def main():
    report = json.loads((DOCS / 'metrics.json').read_text())
    rgb = decode_image((ROOT / 'data_samples/baseline.png').read_bytes())
    result = analyze(rgb, Config())
    (DOCS / 'resultado_exemplo.png').write_bytes(png_bytes(result['overlay']))
    pdf = canvas.Canvas(str(DOCS / 'apresentacao.pdf'), pagesize=(960, 540))
    pdf.setTitle('ColorCount Studio — Visão e interpretação multimodal')
    slides = [
        ('ColorCount Studio', ['Inspeção visual com OpenCV e interpretação por VLM',
                        'Segmentação, contagem e representação gráfica',
                        'Computação Gráfica • Projeto final • 26/11/2026']),
        ('Problema e usuário', ['Inspecionar objetos coloridos separados sobre uma bancada.',
                               'Entrada: foto autorizada ou captura da câmera do navegador.',
                               'Saída: regiões, máscara, caixas, centros e contagem verificável.',
                               'Escopo: cor e conectividade; não reconhece categorias de objetos.']),
        ('Arquitetura', ['Aquisição e validação → redução proporcional → suavização',
                         'Conversão HSV → limiarização → abertura e fechamento',
                         'Componentes conectados → filtro por área → desenho',
                         'Interface Streamlit → comparação → métricas e exportação']),
        ('Pré-processamento', ['Escala proporcional limita o custo sem distorcer a cena.',
                               'Gaussiano reduz ruído; kernels maiores misturam as bordas.',
                               'HSV separa cor, saturação e brilho.',
                               'Abertura remove pontos; fechamento preenche pequenas lacunas.',
                               'As etapas intermediárias ficam visíveis na interface.']),
        ('Método visual', ['Distância circular entre matizes preserva o vermelho na transição 179–0.',
                           'Limiares de saturação e brilho descartam cinzas e sombras profundas.',
                           'Cada componente conectado acima da área mínima recebe um ID.',
                           'Objetos encostados podem formar uma única região.',
                           'Pipeline clássica independente da interpretação por VLM.']),
        ('Computação Gráfica', ['Escala: sx = largura original / largura processada; sy análogo.',
                               'Caixas e centros retornam às coordenadas originais.',
                               'Área estimada = área processada × sx × sy.',
                               'Máscara binária ampliada por vizinho mais próximo.',
                               'Camada ciano com alfa; caixas amarelas; centros magenta.']),
        ('Evidência visual', []),
        ('Interface e falhas', ['Upload, cinco exemplos, foto e vídeo contínuo por WebRTC.',
                              'Controles: cor, tolerância, área, brilho, saturação e kernels.',
                              'Arquivo inválido e ausência de regiões geram mensagens claras.',
                              'Vídeo local; quadro selecionado manualmente para análise com IA.',
                              'Exportação: máscara PNG, imagem anotada PNG e relatório JSON.']),
        ('Avaliação medida', [f"{r['case']}: IoU {r['iou']:.3f} | contagem {r['detected_count']}/{r['expected_count']} | {r['latency_median_ms']:.2f} ms" for r in report['cases']] +
                            ['Mediana de 10 execuções após aquecimento; dados sintéticos.']),
        ('Interpretação multimodal', ['Gemini como padrão; OpenAI como alternativa.',
                                       'Envia original, anotação e contexto medido somente pelo botão.',
                                       'Retorna resumo, resposta, evidências, limites e sugestões.',
                                       'JSON e IDs validados; erros de conteúdo ainda exigem revisão.',
                                       'Chaves no servidor; respostas e prompts exportáveis.']),
        ('Avaliação do VLM', ['Rubrica humana: correta, incompleta, incorreta ou alucinada.',
                              'Taxas calculadas somente entre as respostas revisadas.',
                              'Latência e tokens separados das métricas da pipeline.',
                              'Contratos HTTP testados com respostas simuladas.',
                              'Sem chave configurada: qualidade real do VLM ainda não medida.']),
        ('Limitações e análise', ['Contato: a união das máscaras pode ser boa, mas a contagem falha.',
                                 'Escuridão: o limiar de brilho pode remover um objeto verdadeiro.',
                                 'Fundo da mesma cor, reflexos e sombras alteram a segmentação.',
                                 'IoU/Dice sintéticos não comprovam desempenho em fotos reais.',
                                 'Latência exclui leitura e interface; não representa FPS de vídeo.']),
        ('Reprodução e demonstração', ['Executar: python -m streamlit run app.py',
                                      'Avaliar: python -m scripts.evaluate',
                                      'Testar: python -m pytest -q',
                                      'Mostrar caso simples, contato, sombra e uma foto autorizada.',
                                      'Ensaiar a defesa e validar a câmera no computador da apresentação.']),
        ('Autoria, créditos e próximos passos', ['Código e materiais produzidos com assistência do Codex.',
                                               'Dados sintéticos autorais gerados por formas geométricas.',
                                               'OpenCV, NumPy, Pillow, Streamlit, pytest e ReportLab.',
                                               'IA externa somente por solicitação; usar fotos autorizadas.',
                                               'Registrar integrantes e contribuições efetivas antes da entrega.',
                                               'Próximo passo: validar API real, fotos anotadas e vídeo de segurança.'])]
    for index, (title, lines) in enumerate(slides, 1):
        pdf.setFillColor(HexColor('#102B32'))
        pdf.rect(0, 0, 960, 540, stroke=0, fill=1)
        pdf.setFillColor(HexColor('#55D6B3'))
        pdf.setFont('Helvetica-Bold', 30)
        pdf.drawString(48, 465, title)
        pdf.setFillColor(HexColor('#F0F5F5'))
        pdf.setFont('Helvetica', 18)
        for i, line in enumerate(lines):
            pdf.drawString(48, 390 - i * 46, line)
        if title == 'Evidência visual':
            pdf.drawImage(str(DOCS / 'resultado_exemplo.png'), 210, 70, width=540, height=337.5)
        pdf.setFillColor(HexColor('#9CB6BC'))
        pdf.setFont('Helvetica', 11)
        pdf.drawString(48, 28, 'ColorCount | Computação Gráfica | detalhes e créditos no README')
        pdf.drawRightString(912, 28, f'{index} / {len(slides)}')
        pdf.showPage()
    pdf.save()
    print(DOCS / 'apresentacao.pdf')


if __name__ == '__main__':
    main()
