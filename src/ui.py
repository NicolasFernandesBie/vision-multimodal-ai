"""Componentes da interface. Histórico privado em session_state, sem cache global."""
from datetime import datetime, timezone

import streamlit as st

from src.vlm import (VLMError, context_id, evaluation_summary, get_settings,
                     interpret, request_id)

DEFAULT_QUESTION = 'Descreva a imagem, explique as regiões detectadas e aponte possíveis falhas.'
QUICK_PROMPTS = [
    ('Explicar falhas', 'Analise possíveis erros da segmentação, objetos encostados ou perdidos por iluminação.'),
    ('Descrever formas', 'Descreva a cena e compare as formas geométricas medidas com o que aparece na imagem.'),
    ('Sugerir ajustes', 'Quais ajustes de cor, CLAHE, Watershed ou morfologia melhorariam este resultado?'),
]


def _set_prompt(text: str):
    st.session_state['vlm_question'] = text


def render_assistant(rgb, result, config, root):
    head_l, head_r = st.columns([1.2, 1], vertical_alignment='center')
    with head_l:
        st.markdown('**Assistente IA**')
    with head_r:
        provider = st.selectbox('Provedor', ['Gemini', 'OpenAI'], key='vlm_provider', label_visibility='collapsed')

    settings = None
    try:
        settings = get_settings(provider, root)
    except VLMError as exc:
        st.error(str(exc))

    ready = bool(settings and settings.api_key)
    if ready:
        st.caption(f'Conectado · {settings.model}')
    else:
        st.info(f'Configure a chave de API do {provider} para usar o assistente.')
        with st.expander('Como configurar'):
            if provider == 'Gemini':
                st.markdown('1. Gere uma chave no [Google AI Studio](https://aistudio.google.com/api-keys).\n2. Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e preencha `GEMINI_API_KEY`.\n3. Recarregue a página.')
            else:
                st.markdown('Defina `OPENAI_API_KEY` em `.streamlit/secrets.toml` ou nas variáveis de ambiente e recarregue a página.')

    identity = context_id(rgb, config)
    records = st.session_state.setdefault('vlm_records', [])
    qcols = st.columns(len(QUICK_PROMPTS))
    for col, (label, prompt_text) in zip(qcols, QUICK_PROMPTS):
        col.button(label, key=f'qp_{label}', on_click=_set_prompt, args=(prompt_text,), width='stretch')
    question = st.text_area('Pergunta', DEFAULT_QUESTION, max_chars=1500, height=90, key='vlm_question', label_visibility='collapsed', placeholder='Pergunte sobre a imagem ou a segmentação...')
    consent = st.checkbox(
        f'Autorizar envio ao {provider}',
        key=f'consent_{provider}_{identity[:16]}',
        help='Envia a imagem reduzida, a pergunta e as medições apenas ao clicar em Analisar com IA.',
    )

    wanted = request_id(identity, provider, settings.model if settings else '', question)
    existing = next((r for r in records if r['id'] == wanted), None)
    if st.button('Analisar com IA', type='primary', width='stretch',
                 disabled=not ready or not consent or not question.strip(), key='run_vlm'):
        if existing:
            st.caption('Resultado recuperado desta sessão.')
        else:
            try:
                with st.spinner('Analisando…'):
                    record = interpret(rgb, result, config, question, settings)
                records.append(record)
                del records[:-10]
                existing = record
            except VLMError as exc:
                st.error(str(exc))

    if existing:
        answer = existing['result']
        st.divider()
        st.markdown('**Resumo**')
        st.text(answer['summary'])
        st.markdown('**Resposta**')
        st.text(answer['answer'])
        with st.expander('Evidências', expanded=True):
            for finding in answer['findings']:
                ids = ', '.join(str(i) for i in finding['region_ids'])
                st.caption(f"{finding['source'].upper()}" + (f' · regiões {ids}' if ids else ''))
                st.text(finding['observation'])
        for label, key in [('Limitações', 'limitations'), ('Sugestões', 'suggestions')]:
            if answer[key]:
                with st.expander(label):
                    for entry in answer[key]:
                        st.text('• ' + entry)
        st.caption(f"{existing['provider']} · {existing['model']} · {existing['latency_ms']/1000:.1f} s")
    elif records:
        st.caption('As respostas anteriores estão disponíveis na aba Exportar.')


def render_vlm_evaluation():
    st.markdown('**Revisão das respostas da IA**')
    records = st.session_state.get('vlm_records', [])
    if not records:
        st.caption('Gere uma análise com IA na aba Inspeção para avaliar respostas.')
        return
    index = st.selectbox('Resposta', range(len(records)),
                         format_func=lambda i: f"{records[i]['provider']} · {records[i]['question'][:60]}", key='review_record')
    record = records[index]
    st.text(record['result']['answer'])
    with st.expander('Detalhes completos'):
        st.json({'result': record['result'], 'pipeline': record['pipeline']})
    labels = ['correta', 'incompleta', 'incorreta', 'alucinada']
    previous = record.get('review')
    with st.form(f"review_{record['id']}"):
        classification = st.radio('Classificação', labels, horizontal=True,
                                  index=labels.index(previous['classification']) if previous else None)
        note = st.text_area('Justificativa', value=previous['note'] if previous else '', max_chars=2000, height=80)
        if st.form_submit_button('Salvar avaliação'):
            if classification and note.strip():
                record['review'] = {'classification': classification, 'note': note.strip(),
                                    'timestamp_utc': datetime.now(timezone.utc).isoformat()}
                st.success('Avaliação salva na sessão.')
            else:
                st.error('Selecione uma classificação e escreva a justificativa.')
    summary = evaluation_summary(records)
    if summary['evaluated']:
        st.caption(f"{summary['evaluated']}/{summary['responses']} avaliadas · corretas: {summary['correct_fraction']:.0%} · alucinadas: {summary['hallucinated_fraction']:.0%}")
        st.dataframe([{'Classificação': k, 'Quantidade': v} for k, v in summary['counts'].items()], hide_index=True, width='stretch')


def vlm_export():
    records = st.session_state.get('vlm_records', [])
    return {'records': records, 'evaluation': evaluation_summary(records),
            'scope': 'Até 10 respostas mais recentes desta sessão. Chaves e imagens não incluídas.'}
