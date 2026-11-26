"""Componentes da interface. Histórico privado em session_state, sem cache global."""
from datetime import datetime, timezone
import json

import streamlit as st

from src.vlm import (VLMError, context_id, evaluation_summary, get_settings,
                     interpret, request_id)

DEFAULT_QUESTION = 'Descreva a imagem, explique as regiões detectadas e indique possíveis falhas da segmentação.'


def render_assistant(rgb, result, config, root):
    st.subheader('Assistente visual')
    st.caption('Interpretação da imagem apoiada pelas medições locais.')
    provider = st.selectbox('Provedor de IA', ['Gemini', 'OpenAI'], key='vlm_provider')
    settings = None
    try:
        settings = get_settings(provider, root)
    except VLMError as exc:
        st.error(str(exc))
    ready = bool(settings and settings.api_key)
    if ready:
        st.caption(f'{settings.model} · chave configurada · acesso ainda depende do provedor')
    else:
        st.info('Configure sua chave de API para ativar o assistente. A análise por cor já está disponível.')
        with st.expander('Como conectar sua conta'):
            if provider == 'Gemini':
                st.markdown('1. Crie uma chave no [Google AI Studio](https://aistudio.google.com/api-keys).\n2. Confira o modelo e as cotas gratuitas do projeto.\n3. Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e preencha `GEMINI_API_KEY`.\n4. Recarregue esta página.')
                st.caption('Google AI Pro não significa API ilimitada. Não é necessário ativar faturamento para experimentar modelos elegíveis na camada gratuita.')
            else:
                st.markdown('Configure `OPENAI_API_KEY` em `.streamlit/secrets.toml` ou no ambiente do servidor. A API possui cobrança e limites próprios da conta.')
            st.caption('A chave permanece no servidor e não entra no relatório. Não compartilhe esse arquivo.')
    identity = context_id(rgb, config)
    records = st.session_state.setdefault('vlm_records', [])
    question = st.text_area('O que você quer investigar?', DEFAULT_QUESTION, max_chars=1500, height=115, key='vlm_question')
    consent = st.checkbox('Enviar esta imagem e os resultados ao provedor selecionado', key=f'consent_{provider}_{identity[:16]}')
    st.caption('Envio somente ao clicar em Analisar com IA. São enviadas duas imagens reduzidas, a pergunta e as medições. No Gemini gratuito, o conteúdo pode ser usado para melhorar produtos Google.')
    wanted = request_id(identity, provider, settings.model if settings else '', question)
    existing = next((r for r in records if r['id'] == wanted), None)
    if st.button('Analisar com IA', type='primary', width='stretch',
                 disabled=not ready or not consent or not question.strip(), key='run_vlm'):
        if existing:
            st.caption('Resultado recuperado nesta sessão; nenhuma nova chamada foi feita.')
        else:
            try:
                with st.spinner('Interpretando a imagem…'):
                    record = interpret(rgb, result, config, question, settings)
                records.append(record)
                del records[:-10]
                existing = record
            except VLMError as exc:
                st.error(str(exc))
    if existing:
        answer = existing['result']
        st.divider()
        st.caption('INTERPRETAÇÃO DA IA · REQUER CONFERÊNCIA')
        st.text(answer['summary'])
        st.markdown('**Resposta à sua pergunta**')
        st.text(answer['answer'])
        with st.expander('Observações e evidências', expanded=True):
            for finding in answer['findings']:
                ids = ', '.join(str(i) for i in finding['region_ids'])
                st.caption(f"{finding['source'].upper()}" + (f' · regiões {ids}' if ids else ''))
                st.text(finding['observation'])
        for label, key in [('Limitações', 'limitations'), ('Sugestões de ajuste', 'suggestions')]:
            with st.expander(label):
                for entry in answer[key]:
                    st.text('• ' + entry)
        st.caption(f"{existing['provider']} · {existing['model']} · {existing['latency_ms']/1000:.1f} s · {existing['timestamp_utc']}")
        st.caption('As sugestões não alteram os controles automaticamente.')
    elif records:
        st.caption('As respostas anteriores estão no relatório da sessão. Gere uma análise para esta combinação de imagem, parâmetros e pergunta.')
    else:
        st.caption('Sem análise de IA nesta sessão. Nenhum texto demonstrativo é apresentado como resposta real.')


def render_vlm_evaluation():
    st.subheader('Conferência das respostas da IA')
    records = st.session_state.get('vlm_records', [])
    if not records:
        st.info('Faça uma análise com IA para avaliar a resposta. As métricas de qualidade do VLM dependem de revisão humana.')
        return
    index = st.selectbox('Resposta a revisar', range(len(records)),
                         format_func=lambda i: f"{records[i]['timestamp_utc']} · {records[i]['provider']} · {records[i]['question'][:60]}", key='review_record')
    record = records[index]
    st.caption(f"Imagem/configuração: {record['context_id'][:16]} · modelo {record['model']}")
    st.text(record['result']['answer'])
    st.caption('Confira também os achados e limitações no relatório completo antes de classificar.')
    with st.expander('Resposta completa e contexto medido'):
        st.json({'result': record['result'], 'pipeline': record['pipeline']})
    labels = ['correta', 'incompleta', 'incorreta', 'alucinada']
    previous = record.get('review')
    with st.form(f"review_{record['id']}"):
        classification = st.radio('Classificação humana', labels,
                                  index=labels.index(previous['classification']) if previous else None)
        note = st.text_area('Justificativa e evidência', value=previous['note'] if previous else '', max_chars=2000)
        st.caption('Correta: sustentada pela imagem. Incompleta: omite informação. Incorreta: contradiz evidências. Alucinada: inventa conteúdo sem suporte.')
        if st.form_submit_button('Salvar avaliação'):
            if classification and note.strip():
                record['review'] = {'classification': classification, 'note': note.strip(),
                                    'timestamp_utc': datetime.now(timezone.utc).isoformat()}
                st.success('Avaliação registrada na sessão. Exporte o relatório para preservá-la.')
            else:
                st.error('Selecione uma classificação e justifique sua avaliação.')
    summary = evaluation_summary(records)
    st.write(f"{summary['evaluated']} respostas avaliadas de {summary['responses']} nesta sessão.")
    if summary['evaluated']:
        st.dataframe([{'Classificação': k, 'Quantidade': v} for k, v in summary['counts'].items()], hide_index=True, width='stretch')
        st.caption(f"Corretas: {summary['correct_fraction']:.0%} · alucinadas: {summary['hallucinated_fraction']:.0%} das respostas avaliadas. Amostra de conveniência; não representa acurácia geral.")


def vlm_export():
    records = st.session_state.get('vlm_records', [])
    return {'records': records, 'evaluation': evaluation_summary(records),
            'scope': 'Até 10 respostas mais recentes desta sessão. Chaves e imagens não incluídas.'}
