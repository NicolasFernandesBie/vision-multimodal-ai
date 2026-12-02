# Proposta, Rubrica e Roteiro — ColorCount Studio (Versão Final)

## Problema e escopo

- **Usuário:** pessoa que precisa inspecionar, medir e contar objetos coloridos em bancada.
- **Entradas:** upload de fotografia autorizada (JPEG/PNG/WebP), captura de foto, vídeo ao vivo via WebRTC ou cinco cenas sintéticas de demonstração.
- **Saídas verificáveis:** máscara binária, contornos, caixas delimitadoras, centróides, classificação geométrica (forma, perímetro, circularidade, solidez), recorte ROI, mapa visual de erros (TP/FP/FN), contagem e latência.
- **Técnicas:** pipeline clássica determinística em OpenCV (escala proporcional, Gamma + CLAHE, filtro gaussiano, HSV circular, K-Means local para auto-detecção de cores, morfologia, componentes conectados, Watershed e rastreamento EMA de centróides), com interpretação multimodal opcional via Gemini/OpenAI.

## Cobertura dos requisitos e rubrica (30 pontos)

| Critério / Requisito | Evidência implementada |
|---|---|
| Entrada visual real | Upload JPEG/PNG/WebP, foto e vídeo contínuo WebRTC em `app.py` e `src/live_camera.py` |
| Pré-processamento (≥ 3 operações) | Escala proporcional, Gamma + CLAHE (canal V), suavização gaussiana, conversão HSV e morfologia (abertura/fechamento) em `src/pipeline.py` |
| Método de visão computacional | Segmentação HSV circular, auto-detecção multicor local via K-Means, separação de objetos encostados via Distance Transform + Watershed e análise geométrica de contornos |
| Representação gráfica (≥ 4 conceitos CG) | Mapeamento de coordenadas (`sx`, `sy`), composição alfa, contornos anti-aliased, caixas/centróides/badges, recorte ROI, histograma HSV, mapa de erros TP/FP/FN e trajetórias suavizadas (EMA) em tempo real |
| Interface e interação | Interface minimalista neutra em Streamlit com 4 abas (`Inspeção`, `Pipeline`, `Avaliação`, `Exportar`), barra de entrada destacada, chips clicáveis de cores e toggles de CLAHE/Watershed |
| Avaliação e métricas | IoU, Dice, Precisão, Recall, erro de contagem, mediana/p95 de latência, comparativo Padrão vs CLAHE + Watershed em `docs/metrics.json` e benchmark interativo nas 5 cenas |
| Tratamento de falhas | Validação de formato, bytes, limite de 25 MB / 20 MP, orientação EXIF, feedback de ausência de regiões e alternativa de foto/upload quando a câmera não estiver disponível |
| VLM opcional e ética | Envio manual com consentimento explícito, saída estruturada validada por JSON Schema, atalhos de perguntas, chaves isoladas no servidor e revisão humana (`docs/VLM.md`) |
| Reprodução e testes | `requirements.txt`, `requirements-lock.txt`, caminhos relativos, 5 amostras com referência e 34 testes automatizados (`pytest`) |
| Apresentação | `docs/apresentacao.pdf` (12 slides alinhados à versão final) e roteiro abaixo |

## Evolução do projeto

1. **v1 — Base clássica (26/11/2026):** pipeline HSV + componentes conectados, validação de imagens, 5 cenas sintéticas, avaliação inicial, testes automatizados e integração multimodal opcional (Gemini/OpenAI) + vídeo ao vivo WebRTC.
2. **v2 — Refinamento visual e UX (30/11/2026):** migração para paleta minimalista neutra de estúdio (`#FAFAFA`/`#FFFFFF`/`#18181B`), redução de excesso textual e barra de entrada unificada (Demonstração / Arquivo / Câmera).
3. **Versão final — Aprofundamento em CV e CG (30/11–02/12/2026):** adição de **Gamma + CLAHE** (corrige `dark.png`: IoU `0.619 → 0.981`, contagem `2/3 → 3/3`), **Watershed** (corrige `touching.png`: contagem `2/3 → 3/3`), **K-Means Auto-Detect** offline com chips clicáveis e modo multicor, análise geométrica de contornos, **Inspetor ROI**, espectro HSV, mapa visual de erros TP/FP/FN, benchmark interativo nas 5 cenas e **CentroidTracker** (EMA + trajetórias) na câmera ao vivo. Suíte ampliada para **34 testes passando**.

## Roteiro de defesa (10–15 minutos)

1. **1 min — Problema e usuário:** inspeção visual determinística de objetos coloridos em bancada, entradas reais e saídas verificáveis.
2. **2 min — Arquitetura e privacidade:** fluxo modular (`app.py`, `pipeline.py`, `live_camera.py`, `vlm.py`, `ui.py`), processamento 100% local e envio ao VLM apenas sob consentimento.
3. **3 min — Processamento de imagens e Visão Computacional:** explicar escala proporcional, Gamma + CLAHE, gaussiano, HSV circular, K-Means local (auto-detecção sem API), morfologia, Watershed e análise geométrica.
4. **2 min — Computação Gráfica:** mapeamento `sx`/`sy`, contornos e badges, composição alfa, recorte ROI, mapa de erros TP/FP/FN e trajetórias suavizadas na câmera ao vivo.
5. **3 min — Demonstração ao vivo:**
   - Mostrar `baseline.png`, Inspetor ROI e chips de cores detectadas + modo **Auto (todas)**.
   - Demonstrar as falhas e correções ao vivo: `touching.png` (ativar **Watershed**: 2 → 3) e `dark.png` (ativar **CLAHE**: 2 → 3).
   - Abrir **Avaliação**, mostrar o mapa TP/FP/FN e rodar o **Benchmark nas 5 cenas**.
   - Mostrar upload de foto própria ou câmera ao vivo com trajetórias.
6. **2 min — VLM, limitações e avaliação:** mostrar atalhos de pergunta, validação JSON Schema, rubrica humana contra alucinações e limites do método.
7. **1 min — Reprodução, créditos e encerramento:** `pytest` (34 passed), bibliotecas e declaração de uso de IA.

## Pendências humanas antes da entrega acadêmica

- Registrar os nomes e contribuições efetivas de cada integrante da equipe.
- Validar a câmera física e coletar fotografias reais autorizadas no equipamento da apresentação.
- Executar consultas reais com chave configurada no VLM (se for demonstrar a aba de IA ao vivo) e gravar um vídeo curto de segurança.
