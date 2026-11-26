# ColorCount Studio — inspeção visual e inteligência multimodal

Aplicação de Visão Computacional em Python para localizar e contar regiões coloridas em imagens de peças ou materiais sobre fundo contrastante. O usuário seleciona uma foto ou captura da câmera, ajusta a faixa de cor e recebe máscara, caixas, centros, contagem e tempo de processamento. A pipeline OpenCV produz medições verificáveis. Um VLM opcional (Gemini por padrão, OpenAI como alternativa) interpreta a imagem junto dessas medições, responde perguntas e sugere ajustes. A interpretação não substitui a segmentação nem altera seus resultados.

## Instalação e execução

Ambiente validado: Python 3.14.4 em Linux. Execute na raiz do repositório:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Abra http://localhost:8501. Em Windows, ative com `.venv\Scripts\activate`. Se o Python do Linux não tiver `ensurepip`, use `python3 -m venv --without-pip .venv` e `python3 -m pip --python .venv/bin/python install -r requirements.txt` (requer pip no Python principal). O arquivo `requirements-lock.txt` registra também as dependências transitivas do ambiente testado.


## Conectar o VLM: Gemini / Google AI Studio

O padrão é `gemini-3.5-flash-lite`, cuja documentação lista entrada de imagens e camada gratuita na data desta implementação (26/11/2026). A disponibilidade e as cotas efetivas dependem da conta/projeto. A aplicação não ativa faturamento e não garante gratuidade para um projeto já faturado. Google AI Pro não equivale a API ilimitada; confira separadamente os benefícios de desenvolvedor da assinatura.

1. Abra [API keys no Google AI Studio](https://aistudio.google.com/api-keys) e crie uma chave para seu projeto.
2. Confira o tier e as cotas no AI Studio. Para experimentar sem cobrança, use um projeto na camada gratuita e um modelo elegível.
3. Copie o modelo de configuração:

   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```

4. Edite **localmente** `.streamlit/secrets.toml`, preenchendo `GEMINI_API_KEY`. Não envie sua chave em conversas ou commits. Esse arquivo está no `.gitignore`.
5. Recarregue o aplicativo, selecione Gemini no assistente, escreva a pergunta, marque o envio e clique em **Analisar com IA**.

Também são aceitas variáveis de ambiente `GEMINI_API_KEY` e `GEMINI_MODEL`, que têm prioridade sobre o TOML. Arquivos `.env` não são carregados automaticamente. Para OpenAI, use `OPENAI_API_KEY` e `OPENAI_MODEL`; o modelo padrão é `gpt-4.1-mini` via Responses API. A chave não é exibida, incluída nos relatórios ou enviada ao outro provedor.

### Fluxo de interpretação

A imagem original e sua versão anotada são reduzidas proporcionalmente para no máximo 1280 px, sem ampliar imagens menores, e codificadas em PNG. O contexto inclui cor, parâmetros, tamanho original, quantidade de regiões, cobertura e coordenadas. A IA devolve resumo, resposta, achados com origem (`imagem`, `pipeline` ou `hipótese`), limitações e sugestões. O JSON é validado localmente; IDs inexistentes, recusas, respostas interrompidas e formatos inválidos não são aceitos como análises válidas. Isso não comprova veracidade: a revisão humana continua necessária.

O botão é a única origem de chamadas. Alterar sliders não consulta a API. A mesma combinação de imagem, configuração, pergunta, modelo e versão do prompt reutiliza o resultado em memória da sessão; não há cache compartilhado entre usuários. Até dez respostas são mantidas e podem ser exportadas. Alterar imagem ou parâmetros oculta respostas que não correspondam ao novo contexto. Perguntas são independentes: o histórico não é reenviado como conversa. Em falhas, não há tentativas automáticas que possam multiplicar o consumo; timeout não garante que o provedor deixou de processar a solicitação.

### Avaliação e privacidade do VLM

A aba **Avaliação** permite classificar cada resposta como correta, incompleta, incorreta ou alucinada e justificar a decisão. As taxas usam apenas respostas avaliadas, com denominador explícito. O relatório JSON registra prompts exatos, modelo solicitado/retornado, data UTC, contexto, latência, uso de tokens informado pelo provedor e classificação humana. Não estima custo em reais. Não há métricas inventadas quando nenhuma chamada foi realizada.

Na camada gratuita Gemini, o Google informa que o conteúdo pode ser usado para melhorar produtos; use cenas sintéticas ou fotos autorizadas e não sensíveis. OpenAI recebe `store=false`, o que não substitui as políticas de retenção do provedor. O aplicativo não grava imagens nem respostas em disco automaticamente; para preservá-las, exporte o relatório antes de encerrar a sessão. Consulte [docs/VLM.md](docs/VLM.md) para prompts, casos e protocolo de avaliação.

**Estado de validação:** contratos HTTP e interface foram testados com respostas simuladas e sem consumo de API. A validação real Gemini/OpenAI depende da configuração de uma chave e das cotas da conta. Testes simulados não demonstram qualidade do modelo.

Documentação oficial consultada: [Gemini: preços](https://ai.google.dev/gemini-api/docs/pricing), [cobrança](https://ai.google.dev/gemini-api/docs/billing), [generateContent](https://ai.google.dev/api/generate-content), [benefícios Google AI Pro](https://developers.google.com/profile/help/benefits), [OpenAI: imagens](https://developers.openai.com/api/docs/guides/images-vision) e [saídas estruturadas](https://developers.openai.com/api/docs/guides/structured-outputs).

## Demonstração em cinco minutos

1. Abra Demonstração / Objetos separados com a cor Verde: três regiões.
2. Veja original e resultado; abra Etapas para acompanhar cada transformação.
3. Em Avaliação, compare a máscara com a referência e leia IoU, Dice e erro de contagem.
4. Selecione os casos de ruído, objetos encostados, baixa iluminação e ausência de objetos.
5. Reduza Brilho mínimo no caso escuro; observe a recuperação do objeto. Reduzir área mínima pode introduzir ruído.
6. Envie uma fotografia própria com objetos separados de uma só cor e fundo contrastante. Ajuste a cor e tolerância. No modo Vídeo ao vivo, a câmera transmite continuamente para a pipeline; a opção Foto também está disponível.
7. Na área Assistente visual, conecte o provedor e solicite uma interpretação. Revise a resposta na aba Avaliação.
8. Exporte imagem anotada, máscara e relatório JSON.

## Controles

| Controle | Efeito |
|---|---|
| Cor / matiz | Centro da faixa HSV; matiz OpenCV entre 0 e 179 |
| Tolerância | Distância circular no matiz, incluindo a passagem vermelho 179–0 |
| Saturação mínima | Remove regiões quase cinza |
| Brilho mínimo | Exclui pixels muito escuros |
| Área mínima | Descarta componentes pequenos, em pixels da imagem original |
| Maior lado | Reduz custo de processamento, preservando proporção |
| Suavização | Kernel gaussiano; 1 desabilita; reduz ruído mas mistura bordas |
| Kernel morfológico | Abertura remove pontos; fechamento preenche lacunas; 1 desabilita |
| Opacidade | Intensidade da camada ciano sobre os pixels selecionados |

## Arquitetura e justificativas

`app.py` adquire bytes e controla a interface; `src/pipeline.py` valida, decodifica, processa, representa e mede; `src/vlm.py` prepara o contexto e integra APIs; `src/ui.py` gerencia consulta, histórico e avaliação humana. A sequência é:

1. Validação de formato, tamanho e dimensões; orientação EXIF e composição de transparência sobre branco.
2. Redimensionamento proporcional com interpolação de área: limita o trabalho sem distorcer objetos.
3. Filtro gaussiano: reduz ruído antes da classificação dos pixels.
4. Conversão RGB → HSV: separa matiz, saturação e brilho; limiarização circular seleciona a cor.
5. Abertura e fechamento morfológicos: removem ruído e corrigem pequenas descontinuidades.
6. Componentes conectados e filtro por área: a tarefa principal é segmentação; a contagem é derivada das regiões.
7. Retorno da máscara às dimensões originais por vizinho mais próximo, desenho e cálculo do tempo.

A pipeline local não precisa de pesos, treinamento ou downloads. A interpretação multimodal usa uma API externa somente após ação do usuário. Veja `models/README.md`.

## Computação Gráfica

São demonstrados seis conceitos: escala proporcional, mapeamento de coordenadas, composição com transparência, cores e legenda, desenho de caixas/pontos/rótulos e comparação original/processamento/resultado. Para uma imagem original W×H e processamento w×h, usamos `sx=W/w` e `sy=H/h`; coordenadas são multiplicadas pelo fator de cada eixo, e áreas por `sx*sy`. Fatores separados acomodam o arredondamento das dimensões. Caixas usam limite direito/inferior exclusivo no JSON. A interface redimensiona a imagem já composta, preservando o alinhamento dos elementos.

## Avaliação reproduzível

```bash
python -m pip install -r requirements-dev.txt
python -m scripts.generate_samples
python -m scripts.evaluate
python -m pytest -q
python -m scripts.build_presentation
```

`docs/metrics.json` contém IoU, Dice, erro absoluto de contagem e mediana/p95 de latência em dez execuções após aquecimento. IoU = interseção/união; Dice = 2×interseção/soma das áreas. Duas máscaras vazias recebem 1. O tempo inclui processamento e desenho; exclui leitura, rede e interface. Não equivale a FPS de uma aplicação de vídeo.

Cinco cenas sintéticas determinísticas possuem referência exata: caso simples, ruído, contato, baixa iluminação e ausência de alvo. Os casos difíceis expõem subcontagem e perda de regiões. São testes controlados, sem estimativa de generalização para fotografias. Upload e câmera aceitam entradas reais; antes da defesa, complemente a avaliação com fotos autorizadas e máscaras anotadas manualmente, sem usar as mesmas imagens para escolher parâmetros e estimar a qualidade final.

## Falhas e limites

Arquivos inválidos, vazios, incompatíveis, acima de 25 MB ou 20 MP recebem mensagem. A falta de detecções também é informada. Câmera bloqueada/ausente pode ser substituída por arquivo ou demonstração; sua disponibilidade depende do navegador e das permissões. Não foi possível validar hardware de câmera neste ambiente automatizado.

Objetos encostados são fundidos; reflexos, sombras e fundo da mesma cor afetam a segmentação. A área é estimada após redução; não é medida física. A segmentação não realiza inferência de classe, rastreamento de identidades ou diagnóstico. No vídeo ao vivo, cada quadro é segmentado independentemente; os IDs podem mudar entre quadros. Descrições semânticas da IA são interpretações, sujeitas a erro e revisão humana. IoU só é exibido para os exemplos com referência verde, mesmo ao mudar a cor selecionada.

## Estrutura

```text
app.py                     Interface Streamlit
src/pipeline.py            Validação, segmentação, desenho, métricas
src/vlm.py                 Adaptadores Gemini/OpenAI, prompts, validação
src/ui.py                  Assistente e avaliação humana
src/live_camera.py         Vídeo WebRTC, estado por sessão e seleção de quadro
assets/style.css           Identidade visual e layout responsivo
scripts/                   Geração de dados, avaliação e apresentação
data_samples/              Cinco imagens sintéticas e suas máscaras
models/README.md           Justificativa de ausência de pesos
tests/                     Testes da pipeline e interação da interface
docs/metrics.json          Resultados medidos e ambiente
docs/apresentacao.pdf       Apresentação técnica gerada
docs/PROJETO.md            Proposta, rubrica, evolução e roteiro
requirements*.txt          Dependências de execução e desenvolvimento
```

## Autoria, créditos e privacidade

Implementação e documentação produzidas com assistência do Codex nesta sessão, em 26/11/2026; validação por testes automatizados e avaliação dos casos controlados. O responsável pela entrega deve revisar, compreender e explicar o código e registrar nomes/contribuições reais da equipe em `docs/PROJETO.md`. Não se atribui autoria humana fictícia.

Cenas sintéticas são geradas pelo script deste repositório, sem imagens de terceiros. Bibliotecas utilizadas: OpenCV (https://opencv.org/), NumPy (https://numpy.org/), Pillow (https://python-pillow.github.io/), Streamlit (https://streamlit.io/), pytest (https://pytest.org/) ReportLab (https://www.reportlab.com/), Requests (https://requests.readthedocs.io/) e jsonschema (https://python-jsonschema.readthedocs.io/). Consulte as licenças das distribuições ao redistribuir. Requisitos acadêmicos: `Resumo_Instrucoes_Projeto_Visao_Computacional.md`, fornecido pelo usuário.

Use fotos próprias/autorizadas. Imagens enviadas são processadas na memória do servidor e não são gravadas pelo código; exports são baixados mediante ação do usuário. A pipeline OpenCV é local; ao solicitar a IA, a imagem original e anotada (PNG RGB, maior lado de até 1280 px, sem EXIF), parâmetros, até 100 regiões e a pergunta são enviados ao provedor escolhido. O número total de regiões é preservado mesmo se a lista enviada for truncada. Se hospedada remotamente, também há transmissão ao servidor da aplicação. Telemetria Streamlit está desativada em `.streamlit/config.toml`.


## Câmera em tempo real

Selecione **Câmera → Vídeo ao vivo**, clique em **START** no player e permita a câmera no navegador. **STOP** encerra a transmissão. O áudio está desativado. O vídeo retorna com máscara, caixas e uma faixa de contagem, latência e FPS dos quadros processados. A meta de captura é 15 FPS, limitada a 24; o desempenho real depende da máquina e da conexão. A latência exibida mede a pipeline; não inclui transporte ou exibição.

Ajustes de cor, tolerância e processamento são aplicados durante o vídeo. Para mudar entre 640×480 e 1280×720, pare e reinicie a transmissão. As dimensões pedidas são preferências sujeitas ao dispositivo, com limite solicitado de 1280×720.

**Selecionar quadro para análise** copia somente o quadro original mais recente para o workspace, mantendo-o fixo enquanto o vídeo continua. Abaixo do vídeo, confira essa imagem e use **Analisar com IA** para enviá-la manualmente. Não há envio automático de vídeo, áudio ou sequências temporais ao VLM. A seleção é uma imagem do trecho observado, não análise de movimento ao longo de um clipe. **Descartar quadro selecionado** remove a seleção; parar a câmera apaga o buffer ao vivo, preservando a seleção explícita para análise. Sair do modo ao vivo descarta essa seleção.

O callback de vídeo trabalha fora da thread da interface, protegido por lock. Mantém somente um quadro original recente e uma janela de 30 timestamps para FPS; não grava vídeo. Quadros sem atualização por mais de três segundos não podem ser selecionados. Falhas de processamento não derrubam a transmissão; selecionar um quadro nesse estado mostra o erro. Nenhum callback acessa APIs de IA.

### Conexão e implantação

Use `http://localhost:8501` (ou a porta indicada pelo Streamlit) no computador local, ou HTTPS em implantação remota. Navegadores podem bloquear câmera em HTTP por IP de rede. Câmera ocupada/negada: confira as permissões, feche outros aplicativos ou use o modo Foto/Arquivo.

Por padrão não há servidor ICE externo, adequado a conexões locais que permitam comunicação direta. Redes restritas, containers e WSL podem exigir configuração STUN/TURN. O operador pode definir `WEBRTC_ICE_SERVERS` como uma lista JSON de objetos com `urls` e, para TURN, `username`/`credential`. Não publique credenciais TURN. Esses servidores ajudam a estabelecer/transportar a conexão WebRTC; não são provedores de IA. Em hospedagem remota, quadros são transmitidos ao servidor do aplicativo para o OpenCV.

Dependências adicionais: streamlit-webrtc, aiortc e PyAV (versões no lock). Referência: [documentação oficial streamlit-webrtc](https://github.com/whitphx/streamlit-webrtc). Testes com quadros sintéticos validam atualização de parâmetros, seleção independente, timestamps, parada e ausência de chamadas à IA. Câmera física e negociação de mídia no navegador precisam ser verificadas no equipamento de demonstração.
