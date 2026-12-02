# ColorCount Studio — Visão Computacional e Inteligência Multimodal

Aplicação interativa em Python para segmentação cromática, análise geométrica, rastreamento em tempo real e contagem de objetos coloridos sobre fundo contrastante. O núcleo da solução é determinístico e roda localmente com **OpenCV + NumPy**, oferecendo auto-detecção de cores via **K-Means**, normalização de iluminação (**Gamma + CLAHE**), separação de objetos encostados (**Watershed**), inspeção de **ROI**, mapa visual de erros (**TP/FP/FN**) e rastreamento de trajetórias na câmera ao vivo.

De forma opcional e sob demanda, um modelo de visão e linguagem (**VLM**, Gemini por padrão ou OpenAI como alternativa) interpreta a cena com base nas medições locais, sem substituir nem alterar os resultados da pipeline clássica.

## Instalação e execução

Ambiente validado: Python 3.14 em Linux (WSL2). Na raiz do repositório:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Abra `http://localhost:8501`. Em Windows, ative com `.venv\Scripts\activate`. O arquivo `requirements-lock.txt` fixa as versões exatas das dependências do ambiente testado.

## Funcionalidades principais

### 1. Entradas visuais
- **Demonstração**: 5 cenas sintéticas controladas com máscaras de referência (`baseline`, `noise`, `touching`, `dark`, `empty`).
- **Arquivo**: upload de imagens reais em JPEG, PNG ou WebP (até 25 MB e 20 MP), com correção EXIF e composição de transparência sobre branco.
- **Câmera**: modo **Foto** e **Vídeo ao vivo** via WebRTC (áudio desligado) com processamento por quadro, contagem, latência, FPS e **rastreamento de centróides com suavização EMA e trajetórias** (`CentroidTracker`).

### 2. Pipeline clássica de Visão Computacional (`src/pipeline.py`)
- **Escala proporcional (`INTER_AREA`)**: limita o maior lado de trabalho preservando proporções.
- **Normalização de iluminação (`Gamma + CLAHE`)**: correção gama e equalização adaptativa no canal V (HSV), recuperando objetos em cenas escuras sem deslocar o matiz.
- **Suavização gaussiana**: atenua ruído de aquisição antes da classificação cromática.
- **Segmentação HSV circular**: mede distância angular no matiz (0–179), tratando corretamente a transição do vermelho (179–0), combinada a limiares de saturação e brilho.
- **Auto-detecção de cores local (`K-Means`)**: identifica automaticamente as cores dominantes da imagem no espaço circular $(\cos 2h, \sin 2h)$ **sem usar API externa**, gerando chips clicáveis de 1 clique e o modo **Auto (todas as cores)**.
- **Morfologia matemática**: abertura e fechamento com kernel elíptico removem pontos isolados e fecham pequenas lacunas.
- **Separação Watershed**: transformada de distância euclidiana + detecção de picos locais + `cv2.watershed` para separar objetos em contato.
- **Análise geométrica por contorno**: calcula área estimada, perímetro, circularidade ($4\pi A / P^2$), solidez (área / envoltória convexa) e classifica a forma (`Círculo`, `Triângulo`, `Quadrado`, `Retângulo`, `Polígono`, `Irregular`).

### 3. Computação Gráfica e visualização
- **Mapeamento de coordenadas**: retorno exato de caixas, contornos, centróides e áreas da resolução processada $(w \times h)$ para a original $(W \times H)$ via $s_x = W/w$ e $s_y = H/h$.
- **Composição gráfica**: máscara ciano translúcida (composição alfa), contornos anti-aliased, caixas delimitadoras, centróides e etiquetas legíveis em badge (`#1 Círculo`).
- **Inspetor de ROI**: seleção e recorte ampliado de qualquer objeto detectado com tabela geométrica individual.
- **Espectro de matiz (HSV)** e **mapa de distância** (quando Watershed está ativo).
- **Mapa visual de erros (TP / FP / FN)**: destaca acertos (verde), falsos positivos (vermelho) e falsos negativos (azul) sobre a imagem em tons de cinza.
- **Rastreamento temporal e trajetórias**: trilhas suaves de movimento em tempo real na câmera ao vivo.

### 4. Interface e controles

| Controle | Efeito |
|---|---|
| Fonte da imagem | Alterna entre `Demonstração`, `Arquivo` (upload) e `Câmera` (`Vídeo ao vivo` / `Foto`) |
| Cor alvo | Presets de cor, `Auto (todas as cores)` (K-Means local) ou `Personalizada` (seletor hex) |
| Cores na foto (local) | Chips clicáveis gerados automaticamente pelo K-Means para isolar uma cor ou ver todas |
| Tolerância | Distância circular no matiz (0–90) |
| Área mínima (px) | Descarta componentes menores na escala da imagem original |
| Normalizar iluminação (CLAHE) | Ativa correção gama + CLAHE no canal V (HSV) |
| Separar encostados (Watershed) | Ativa separação de instâncias em contato via transformada de distância + Watershed |
| Ajustes avançados | Saturação mínima, brilho mínimo, opacidade da máscara, resolução, suavização e morfologia |

## Conectar o VLM (opcional): Gemini ou OpenAI

O padrão é `gemini-3.5-flash-lite` (OpenAI `gpt-4.1-mini` como alternativa). O assistente **nunca** é acionado automaticamente: o envio ocorre apenas quando o usuário marca o consentimento e clica em **Analisar com IA**.

1. Copie o modelo de segredos:
   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
2. Preencha `GEMINI_API_KEY` (obtida no [Google AI Studio](https://aistudio.google.com/api-keys)) ou `OPENAI_API_KEY` em `.streamlit/secrets.toml` (arquivo ignorado pelo Git) ou via variáveis de ambiente.
3. Recarregue o aplicativo, escolha um atalho de pergunta (ou digite a sua), autorize o envio e clique em **Analisar com IA**.

A resposta estruturada é validada por JSON Schema (`src/vlm.py`), separando observações da imagem, medições da pipeline e hipóteses. Na aba **Avaliação**, cada resposta pode ser revisada manualmente como `correta`, `incompleta`, `incorreta` ou `alucinada`. Consulte [docs/VLM.md](docs/VLM.md) para o protocolo completo.

## Avaliação reproduzível

```bash
python -m pip install -r requirements-dev.txt
python -m scripts.generate_samples
python -m scripts.evaluate
python -m pytest -q
python -m scripts.build_presentation
```

Resultados medidos em `docs/metrics.json` (mediana de 10 execuções após aquecimento nas 5 cenas sintéticas):

| Cena | Padrão (IoU) | Padrão (Cont.) | CLAHE + Watershed (IoU) | CLAHE + Watershed (Cont.) |
|---|---:|---:|---:|---:|
| `baseline.png` | 1.000 | 3/3 | 0.982 | 3/3 |
| `noise.png` | 0.998 | 3/3 | 0.985 | 3/3 |
| `touching.png` | 1.000 | 2/3 | 0.978 | **3/3** |
| `dark.png` | 0.619 | 2/3 | **0.981** | **3/3** |
| `empty.png` | 1.000 | 0/0 | 1.000 | 0/0 |

A aba **Avaliação** também permite rodar esse **benchmark completo nas 5 cenas** ao vivo com qualquer combinação de parâmetros.

## Roteiro rápido de demonstração (5 minutos)

1. Em **Demonstração → 01 • Objetos separados**, mostre a detecção verde (3 regiões), o **Inspetor de ROI** (recorte + forma/circularidade) e a aba **Pipeline**.
2. Clique nos chips de **Cores na foto (local)** e em **Auto (todas)** para mostrar a detecção multicor offline via K-Means.
3. Abra **03 • Falha: objetos encostados** (contagem 2/3) e ative **Separar encostados (Watershed)** (contagem 3/3 + mapa de distância).
4. Abra **04 • Falha: baixa iluminação** (contagem 2/3) e ative **Normalizar iluminação (CLAHE)** (contagem 3/3).
5. Na aba **Avaliação**, mostre o **Mapa de erros (TP/FP/FN)** e execute o **Benchmark nas 5 cenas**.
6. Teste uma imagem real em **Arquivo** ou a câmera em tempo real em **Câmera → Vídeo ao vivo** (com trajetórias `T1`, `T2`...).
7. Opcionalmente, clique em um atalho no **Assistente IA**, autorize o envio e exporte o pacote completo na aba **Exportar**.

## Limitações conhecidas

- Fundo da mesma cor do objeto, reflexos especulares fortes e oclusão parcial ainda degradam a segmentação cromática.
- A segmentação clássica não classifica categorias semânticas de objetos (apenas cor, conectividade e geometria).
- Cenas sintéticas validam a correção da pipeline, mas não substituem a avaliação em fotografias reais autorizadas.
- Respostas de VLMs são interpretações probabilísticas sujeitas a alucinação e requerem revisão humana.
- Câmera WebRTC depende de permissões do navegador e `localhost`/HTTPS; em redes restritas, pode exigir `WEBRTC_ICE_SERVERS`.

## Estrutura do projeto

```text
app.py                     Interface Streamlit (Inspeção, Pipeline, Avaliação, Exportar)
src/pipeline.py            Validação, CLAHE, HSV, K-Means, Watershed, geometria, ROI e métricas
src/live_camera.py         Vídeo WebRTC em tempo real, CentroidTracker (EMA + trajetórias)
src/vlm.py                 Adaptadores Gemini/OpenAI, prompts versionados e validação JSON Schema
src/ui.py                  Assistente IA, atalhos de pergunta e revisão humana
assets/style.css           Tema minimalista neutro de estúdio
scripts/                   Geração de amostras, avaliação comparativa e geração do PDF de slides
data_samples/              Cinco cenas sintéticas e máscaras de referência
models/README.md           Justificativa técnica sobre ausência de pesos locais
tests/                     34 testes automatizados (pipeline, câmera, VLM e interface)
docs/metrics.json          Resultados medidos (Padrão vs CLAHE + Watershed)
docs/apresentacao.pdf      Apresentação técnica final (12 slides)
docs/PROJETO.md            Proposta, cobertura da rubrica e roteiro de defesa
docs/VLM.md                Protocolo de testes e rubrica humana do VLM
requirements*.txt          Dependências de execução, lock e desenvolvimento
```

## Créditos, IA e privacidade

- **Bibliotecas**: OpenCV, NumPy, Pillow, Streamlit, streamlit-webrtc, aiortc, PyAV, pytest, ReportLab, Requests e jsonschema.
- **Uso de ferramentas de IA**: implementação, refinamento visual, documentação e testes desenvolvidos com assistência de Codex e Antigravity, com validação automatizada (`34 passed`) e avaliação reproduzível.
- **Privacidade**: imagens processadas apenas em memória; telemetria do Streamlit desativada em `.streamlit/config.toml`; envio ao VLM somente mediante ação e consentimento explícito; chaves de API nunca são exportadas.
