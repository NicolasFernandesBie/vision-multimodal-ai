# Resumo das instruções — Projeto Final de Visão Computacional e Inteligência Multimodal

> **Disciplina:** Computação Gráfica  
> **Valor:** 30 pontos  
> **Produto esperado:** aplicação funcional, código-fonte, documentação, métricas e apresentação técnica.

Este documento resume e explica as instruções do projeto final. O documento original da disciplina deve ser consultado em caso de dúvida ou para conferir a redação integral de algum requisito.

## Sumário

1. [Visão geral](#1-visão-geral)
2. [Objetivos de aprendizagem](#2-objetivos-de-aprendizagem)
3. [Escolha do problema](#3-escolha-do-problema)
4. [Arquitetura mínima](#4-arquitetura-mínima)
5. [Requisitos obrigatórios](#5-requisitos-obrigatórios)
6. [Computação Gráfica na solução](#6-computação-gráfica-na-solução)
7. [Tecnologias e níveis de aprofundamento](#7-tecnologias-e-níveis-de-aprofundamento)
8. [Uso de VLM](#8-uso-de-vlm)
9. [Etapas de desenvolvimento](#9-etapas-de-desenvolvimento)
10. [Entregáveis](#10-entregáveis)
11. [Apresentação e demonstração](#11-apresentação-e-demonstração)
12. [Avaliação: rubrica de 30 pontos](#12-avaliação-rubrica-de-30-pontos)
13. [Métricas sugeridas](#13-métricas-sugeridas)
14. [Autoria, IA e privacidade](#14-autoria-ia-e-privacidade)
15. [Checklist antes da entrega](#15-checklist-antes-da-entrega)
16. [Estrutura recomendada de pastas](#16-estrutura-recomendada-de-pastas)
17. [Plano prático para começar](#17-plano-prático-para-começar)

## 1. Visão geral

A equipe deve criar uma aplicação interativa que receba imagens, vídeos ou uma transmissão de câmera, processe o conteúdo visual e apresente resultados úteis e verificáveis. A solução deve combinar processamento de imagens, uma tarefa de visão computacional, representação gráfica dos resultados, interação com o usuário e avaliação da qualidade e do desempenho.

A **visão computacional é obrigatória e deve ser o núcleo do projeto**. Um modelo de visão e linguagem (VLM) pode ser acrescentado para interpretar resultados, responder perguntas sobre a cena ou produzir explicações, mas não pode substituir a pipeline visual obrigatória.

## 2. Objetivos de aprendizagem

O projeto deve demonstrar que a equipe consegue:

- Aplicar operações de processamento digital de imagens a um problema concreto.
- Usar e interpretar modelos ou métodos que reconheçam objetos, regiões, movimentos ou padrões.
- Converter resultados numéricos e coordenadas em informações gráficas claras.
- Criar uma interface para configurar a entrada, executar a análise e explorar os resultados.
- Avaliar qualidade, desempenho, erros e limitações.
- Documentar decisões técnicas, dados, modelos, recursos externos e ferramentas de IA utilizados.

## 3. Escolha do problema

Escolha um problema que dependa de interpretar conteúdo visual e defina uma saída que possa ser conferida. Exemplos de tarefas incluem:

- Localização ou detecção de objetos.
- Classificação de imagens.
- Segmentação de regiões.
- Rastreamento de objetos ou movimentos.
- Estimativa de pose ou reconhecimento de mãos.
- Reconhecimento óptico de caracteres (OCR).
- Detecção de anomalias ou comparação de imagens.
- Respostas a perguntas sobre uma cena, desde que apoiadas por uma pipeline visual.

Possíveis contextos incluem acessibilidade, indústria, segurança, mobilidade, saúde e movimento (sem diagnóstico médico), realidade aumentada, documentos, meio ambiente e comércio/estoque. **O tema em si não determina a nota:** importa a coerência entre problema, técnica, aplicação e evidências.

O trabalho pode ser individual ou em equipe, conforme definição do professor. Em trabalhos coletivos, registrem a contribuição de cada integrante.

## 4. Arquitetura mínima

A aplicação deve implementar e documentar o fluxo abaixo:

1. **Aquisição:** receber imagem, conjunto de imagens, vídeo, webcam ou captura de tela.
2. **Preparação:** validar a entrada e aplicar operações necessárias, como redimensionamento, recorte, normalização ou conversão de cores.
3. **Análise visual:** executar a técnica escolhida e produzir uma saída estruturada — por exemplo, classes, coordenadas, máscaras, pontos, texto ou trajetórias.
4. **Representação:** transformar a saída em elementos visuais, como caixas delimitadoras, máscaras, esqueletos, trajetórias, mapas ou indicadores.
5. **Interação:** permitir selecionar entradas, alterar parâmetros, executar a análise e compreender os resultados.
6. **Avaliação:** registrar métricas de qualidade e tempo, limitações e exemplos de erros.
7. **Interpretação multimodal (opcional):** se houver VLM, informar o que é enviado ao modelo, registrar prompts, exibir respostas e verificar erros ou alucinações.

## 5. Requisitos obrigatórios

| Requisito | O que precisa ser demonstrado |
|---|---|
| Entrada visual | Pelo menos uma fonte real de imagens, vídeos ou câmera. Inclua dados de demonstração quando necessários. |
| Pré-processamento | Pelo menos **três operações** adequadas ao problema, explicadas e justificadas. Exemplos: redimensionamento, filtros, conversão de cores, limiarização, morfologia, bordas ou correção de perspectiva. |
| Tarefa visual | Pelo menos **uma tarefa principal**: classificação, detecção, segmentação, pose, mãos, rastreamento, OCR, comparação de imagens ou detecção de anomalias. |
| Saída gráfica | Resultados sobre a imagem ou em visualização associada, com cores, rótulos, legenda e informações compreensíveis. |
| Interface | Interface utilizável. Notebook pode apoiar o desenvolvimento, mas **não pode ser a única forma de interação** na entrega final. |
| Configuração | O usuário deve selecionar a entrada e alterar **pelo menos dois parâmetros relevantes**, sem editar o código. |
| Métricas | Apresentar ao menos **uma medida de qualidade e uma de desempenho**, adequadas à tarefa. |
| Reprodução | Informar versão do Python, dependências, comando de execução, estrutura de pastas e origem dos modelos/pesos. |
| Tratamento de falhas | Informar claramente sobre entradas inválidas, câmera indisponível, arquivo incompatível e ausência de detecções, sem encerrar inesperadamente. |

## 6. Computação Gráfica na solução

A aplicação precisa implementar e explicar **pelo menos quatro** dos itens a seguir:

- Mapeamento de coordenadas entre modelo, imagem original e interface.
- Redimensionamento com manutenção da proporção.
- Transformações geométricas, como translação, rotação, escala ou perspectiva.
- Composição por camadas e transparência.
- Uso de cores, máscaras, mapas de calor ou legendas.
- Desenho de caixas, contornos, pontos, linhas, trajetórias ou esqueletos.
- Atualização de elementos gráficos em tempo real.
- Interpolação, suavização ou estabilização de coordenadas entre quadros.
- Seleção e recorte de regiões de interesse.
- Visualização comparativa da imagem original, processada e resultado final.

## 7. Tecnologias e níveis de aprofundamento

A linguagem principal deve ser **Python**. São permitidas bibliotecas como OpenCV, Pillow, NumPy, MediaPipe, Ultralytics YOLO, PyTorch, TensorFlow, Transformers ou equivalentes. Para a interface, podem ser usados Streamlit, Gradio, PySide6, Tkinter, Pygame ou uma aplicação web simples. Justifique e documente outras tecnologias.

Há três abordagens possíveis:

- **Fundamentos:** OpenCV e métodos clássicos, como filtros, segmentação por cor, contornos, perspectiva, movimento, fluxo óptico ou comparação de imagens. Exige controle técnico e avaliação adequados.
- **Modelos visuais:** detecção, pose, segmentação ou OCR com modelo pré-treinado ou ajustado. É necessário interpretar as saídas, visualizá-las, testar e analisar erros.
- **Multimodal:** pipeline de visão computacional integrada a um VLM para perguntas, descrições ou explicações em linguagem natural. Exige validação e discussão de alucinações.

Usar um modelo mais complexo **não garante nota maior**. A avaliação considera adequação, implementação, evidências e domínio técnico.

## 8. Uso de VLM

O VLM é opcional. Se utilizado:

- Não pode ser a única técnica nem substituir o processamento visual obrigatório.
- Identifique o modelo ou serviço e explique como a imagem foi preparada.
- Registre e explique os prompts principais.
- Monte casos de teste e classifique as respostas como corretas, incompletas, incorretas ou alucinadas.
- Apresente as respostas como interpretações, sem afirmar certezas que a aplicação não consegue sustentar.
- Evite enviar imagens pessoais ou sensíveis a serviços externos. Se isso for indispensável, documente os cuidados adotados.

## 9. Etapas de desenvolvimento

| Etapa | Marco | Evidência esperada |
|---|---|---|
| 1. Proposta | Problema, usuário, entrada, saída, técnica inicial, fontes de dados e divisão de tarefas. | Proposta registrada e escopo definido. |
| 2. Protótipo visual | Leitura de entrada, pré-processamento, primeira saída visual e exemplo mínimo executável. | Protótipo que possa ser executado. |
| 3. Versão intermediária | Modelo integrado, interface, configurações, testes iniciais, métricas e análise de falhas. | Versão testável com evidências iniciais. |
| 4. Versão final | Aplicação estável, documentação, testes, apresentação, créditos e pacote organizado. | Entrega reproduzível e pronta para avaliação. |

Registre a evolução no histórico do repositório, em um diário breve de desenvolvimento ou em evidências datadas equivalentes. As datas devem ser preenchidas conforme o calendário informado pelo professor.

## 10. Entregáveis

1. **Código-fonte:** arquivos necessários para execução, organizados e sem temporários desnecessários.
2. **README:** problema, funcionalidades, instalação, execução, controles, parâmetros, estrutura, modelos, limitações e exemplos de uso.
3. **Dependências:** `requirements.txt` ou instruções equivalentes, incluindo versões relevantes.
4. **Dados de demonstração:** imagens ou vídeos autorizados para testar sem depender exclusivamente de webcam.
5. **Apresentação:** PPTX ou PDF com construção, decisões, testes, métricas e resultados.
6. **Créditos:** fontes de dados, modelos, pesos, códigos, imagens, vídeos, bibliotecas e ferramentas de IA.
7. **Demonstração:** aplicação executável na avaliação. Recomenda-se também um vídeo curto de segurança para incompatibilidades de ambiente.

## 11. Apresentação e demonstração

A exposição recomendada é de **10 a 15 minutos**, seguida de demonstração e perguntas. Todos os integrantes devem participar e estar preparados para explicar a pipeline, o código, as métricas e as limitações.

Inclua, de preferência, nesta ordem:

1. Problema, usuário e resultado esperado.
2. Fontes de imagens/vídeos/dados e cuidados de autorização e privacidade.
3. Arquitetura e fluxo dos dados.
4. Pré-processamento e justificativa de cada operação.
5. Método/modelo visual e interpretação de suas saídas.
6. Mapeamento de coordenadas e representação gráfica.
7. Interface, parâmetros e tratamento de falhas.
8. Testes, métricas, acertos e erros.
9. Integração com VLM, prompts e alucinações, se aplicável.
10. Evolução, dificuldades, demonstração, contribuição dos integrantes e créditos.

## 12. Avaliação: rubrica de 30 pontos

| Critério | Pontos | Evidências principais |
|---|---:|---|
| Problema e planejamento | 2,0 | Problema, usuário, entradas/saídas, escopo, etapas e divisão de tarefas. |
| Processamento de imagens | 4,0 | Operações adequadas, sequência coerente, parâmetros explicados e relação com o problema. |
| Método de visão computacional | 6,0 | Implementação, integração, interpretação, adequação e funcionamento nos casos demonstrados. |
| Representação gráfica | 5,0 | Coordenadas, caixas/máscaras/pontos/trajetórias, cores, legendas e legibilidade. |
| Interface e interação | 3,0 | Seleção de entradas, controles, parâmetros, feedback e facilidade de uso. |
| Avaliação e métricas | 3,0 | Casos de teste, métricas de qualidade/desempenho, erros, limites e comparação. |
| Qualidade do código | 2,0 | Organização, nomes, coesão, caminhos, dependências e ausência de duplicação desnecessária. |
| Documentação | 2,0 | README, arquitetura, decisões, modelos, dados, parâmetros, resultados, limites, créditos e uso de IA. |
| Apresentação e defesa | 2,0 | Demonstração, clareza, domínio técnico e participação. |
| Ética e privacidade | 1,0 | Autorização de dados, fontes, licenças e tratamento responsável das pessoas representadas. |
| **Total** | **30,0** | A pontuação depende do que estiver implementado, demonstrado e compreendido. |

**Implicação prática:** método visual e representação gráfica somam 11 pontos; processamento de imagens soma outros 4. Portanto, priorize uma pipeline funcional e resultados visuais corretos, não apenas uma ideia sofisticada.

## 13. Métricas sugeridas

Escolha métricas compatíveis com a tarefa e explique como foram calculadas. Exemplos:

| Tarefa | Métricas ou evidências possíveis |
|---|---|
| Classificação | Acurácia, precisão, recall, F1, matriz de confusão e tempo por imagem. |
| Detecção | Precisão, recall, IoU, mAP (quando disponível), falsos positivos/negativos e latência. |
| Segmentação | IoU, Dice, comparação visual das máscaras e tempo de processamento. |
| Pose/mãos | Estabilidade dos pontos, falhas de detecção, erro em situações definidas e FPS. |
| Rastreamento | Contagem correta, perda de alvos, trocas de identidade, trajetórias e FPS. |
| OCR | Taxa de caracteres ou palavras corretas, exemplos de erro e tempo por documento. |
| VLM | Casos de teste, proporção de respostas corretas/incompletas/incorretas/alucinadas e latência. |

## 14. Autoria, IA e privacidade

- Credite código, modelos, pesos, dados, imagens, vídeos, tutoriais e exemplos externos.
- Identifique e explique trechos adaptados.
- Registre ferramentas de IA utilizadas, finalidade, partes afetadas e como o resultado foi verificado.
- Cada integrante deve compreender as partes centrais. A defesa pode individualizar a nota conforme participação e domínio.
- Cópia não declarada ou solução pronta apresentada como autoral pode ser tratada conforme as normas acadêmicas.
- Use dados autorizados e evite expor pessoas ou informações sensíveis sem justificativa e cuidado adequados.

## 15. Checklist antes da entrega

- [ ] A aplicação inicia pelo comando informado no README.
- [ ] Há pelo menos uma entrada de demonstração incluída.
- [ ] A interface permite selecionar entrada e alterar parâmetros sem editar código.
- [ ] A pipeline de pré-processamento está documentada e contém pelo menos três operações justificadas.
- [ ] As saídas do modelo viram elementos gráficos compreensíveis.
- [ ] Foram implementados e explicados pelo menos quatro elementos/conceitos de Computação Gráfica.
- [ ] A aplicação trata arquivos inválidos, câmera ausente e ausência de detecções.
- [ ] Há ao menos uma métrica de qualidade e uma de desempenho calculadas em casos identificados.
- [ ] Foram registrados acertos, erros e limitações.
- [ ] Os caminhos são relativos e o `requirements.txt` foi testado.
- [ ] Dados, modelos, códigos e recursos externos estão creditados.
- [ ] O uso de IA e VLM está declarado, se aplicável.
- [ ] A apresentação mostra a evolução e a contribuição dos integrantes.
- [ ] Existe cópia de segurança da aplicação e dos materiais da apresentação.

## 16. Estrutura recomendada de pastas

```text
projeto/
├── app.py                 # Ponto de entrada da aplicação
├── src/                   # Aquisição, pré-processamento, modelo, visualização e métricas
├── assets/                # Ícones, fontes e recursos da interface
├── data_samples/          # Imagens/vídeos autorizados para demonstração
├── models/                # Configurações ou instruções para obter pesos
├── tests/                 # Casos de teste, resultados esperados e avaliação
├── docs/                  # Capturas, diagramas, apresentação e registros
├── requirements.txt       # Dependências necessárias
└── README.md              # Instalação, execução, uso, arquitetura, limites e créditos
```

Evite incluir pesos muito grandes quando puder documentar um link confiável para obtê-los. Garanta que a aplicação use caminhos relativos para ser reproduzida em outro computador.

## 17. Plano prático para começar

1. Definam um problema pequeno, um usuário e uma saída que possa ser validada.
2. Escolham uma entrada de demonstração autorizada e uma técnica compatível com o tempo disponível.
3. Implementem primeiro a aquisição e as três operações de pré-processamento; salvem imagens intermediárias para comparação.
4. Façam a tarefa visual funcionar em pelo menos um caso e exibam a saída sobre ou ao lado da imagem.
5. Construam a interface, acrescentando seleção de entrada e dois controles úteis.
6. Implementem pelo menos quatro conceitos de Computação Gráfica aplicáveis ao projeto.
7. Criem um conjunto de testes, calculem métricas de qualidade e desempenho e documentem falhas.
8. Organizem código, dependências, README, créditos e evidências de evolução.
9. Ensaiem a demonstração e preparem uma alternativa gravada para problemas de ambiente.

> **Prioridade para uma boa entrega:** um sistema menor, funcional, reproduzível e bem avaliado tende a ser mais convincente do que uma solução ambiciosa sem testes, interface ou explicação técnica.
