# Proposta e evidências — ColorCount

## Problema e escopo

Usuário: pessoa que precisa inspecionar uma pequena coleção de objetos coloridos em bancada. Entrada: fotografia autorizada ou captura da câmera. Saída verificável: máscara de cor, regiões delimitadas e contagem. Escopo: objetos separados e fundo contrastante. Técnica: processamento clássico em HSV e componentes conectados, com interpretação multimodal opcional por Gemini/OpenAI.

## Cobertura dos requisitos

| Requisito | Evidência |
|---|---|
| Fonte visual real | Upload JPEG/PNG/WebP e câmera no navegador em app.py |
| Três operações | Redimensionamento, gaussiano, RGB/HSV, limiarização e morfologia em src/pipeline.py |
| Tarefa visual | Segmentação por cor e contagem de componentes |
| Saída gráfica | Máscara ciano, caixas/IDs amarelos, centros magenta e legenda |
| Interface e parâmetros | Streamlit com entrada, cor, tolerância, área, brilho, kernels |
| Qualidade/desempenho | IoU, Dice, erro de contagem, mediana/p95 em docs/metrics.json |
| Quatro conceitos gráficos | Seis conceitos explicados no README |
| Reprodução | Dependências, lock, comandos e cinco exemplos incluídos |
| Tratamento de falhas | Validação de bytes, formato/dimensões; feedback de ausência de regiões; alternativa à câmera |
| Apresentação | docs/apresentacao.pdf e roteiro abaixo |

## Registro de desenvolvimento — 26/11/2026

Etapas realizadas na mesma sessão: definição do escopo clássico; implementação da pipeline e mapeamento de coordenadas; integração da interface; criação de cenas e máscaras controladas; testes automatizados; avaliação e geração dos materiais. Este registro não representa semanas de trabalho nem substitui marcos do calendário do professor. Consulte os resultados reais em metrics.json e a execução de pytest.

## Roteiro de defesa (10–15 minutos)

- 1 min: problema, usuário e condições de uso.
- 2 min: entrada, fontes, privacidade e arquitetura.
- 3 min: explicar gaussiano, HSV, morfologia e componentes.
- 2 min: escalas, caixas, centro e composição alfa.
- 2 min: controles, exportação e ausência de detecção.
- 2 min: métricas e falhas por contato/iluminação.
- 2 min: demonstração com uma fotografia própria, conclusões e créditos.

Demonstração alternativa: as cinco imagens incluídas funcionam sem webcam e sem internet. A apresentação inclui evidência visual da pipeline. Vídeo de segurança é recomendado pelo enunciado, mas ainda não foi gravado.

## Pendências humanas antes da entrega acadêmica

- Registrar os nomes e contribuições efetivos dos integrantes; não foram informados.
- Confirmar calendário, composição da equipe e requisitos no documento original do professor.
- Testar a câmera física e coletar fotografias reais autorizadas com referência manual.
- Ensaiar a defesa, explicar cada etapa e arquivar cópia dos materiais.

## Uso de IA

Codex auxiliou escopo, código, testes, dados sintéticos e documentação. As referências sintéticas vêm de formas geométricas desenhadas programaticamente, não de um modelo generativo. A integração VLM está em src/vlm.py, com prompt versionado e validação de formato. Os testes de contrato usam respostas simuladas; nenhuma qualidade real do VLM é presumida. A validação automatizada cobre entradas inválidas, cor circular, escala, limites do método e estados da interface; não comprova acurácia em cenários reais.


## Refinamento multimodal — 26/11/2026

Interface reorganizada em workspace, pipeline, avaliação e relatório. Ciano e cor personalizada permitem trabalhar com logotipos como o exemplo apresentado. Gemini passa a ser o provedor padrão considerando a assinatura Google AI Pro informada; OpenAI permanece como alternativa. Não foi configurado faturamento nem incluída credencial.

O VLM recebe duas imagens e contexto medido, mas não controla os parâmetros e não substitui OpenCV. O usuário confirma o envio pelo próprio botão da interface. Há cache por sessão, proteção contra resultados desatualizados, tratamento de erros de API, exportação de prompts e avaliação humana. O protocolo completo está em VLM.md. Falta executar a avaliação real com uma chave da conta e registrar os resultados antes da defesa.


## Vídeo ao vivo — 26/11/2026

Implementado WebRTC com áudio desligado e segmentação por quadro. O vídeo exibe contagem, latência local e FPS observado. Um buffer de um quadro permite selecionar uma imagem para análise manual pelo VLM; não são enviados clipes automaticamente. IDs identificam componentes do quadro atual, sem associação temporal. Testes sintéticos cobrem callbacks e seleção; câmera física e conectividade continuam dependentes do ambiente de apresentação.
