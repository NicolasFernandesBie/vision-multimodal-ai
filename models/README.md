# Pipeline local e modelos multimodais

A segmentação usa HSV e componentes conectados do OpenCV, sem pesos ou treinamento. Seus parâmetros estão em Config, em src/pipeline.py.

O VLM opcional padrão é Gemini (`gemini-3.5-flash-lite`) via generateContent; a alternativa é OpenAI (`gpt-4.1-mini`) via Responses API. Ambos recebem imagens e retornam interpretação estruturada, sem modificar máscaras ou contagens. Os modelos podem ser definidos em GEMINI_MODEL/OPENAI_MODEL no ambiente ou .streamlit/secrets.toml e precisam suportar imagens e JSON Schema.

Não há pesos locais. O acesso, as cotas e a cobrança dependem do provedor/conta. Veja o README para configuração e docs/VLM.md para protocolo de validação. Nenhum teste com respostas simuladas comprova acesso real ou qualidade desses modelos.
