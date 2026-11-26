import base64
import json
from dataclasses import replace
from unittest.mock import Mock

import numpy as np
import pytest
import requests

from src.pipeline import Config, analyze, decode_image
from src.vlm import (Settings, VLMError, context_id, evaluation_summary,
                     get_settings, interpret, prepare_image, request_id)

ANSWER = {'summary': 'Uma região verde.', 'answer': 'Há uma região conectada.',
          'findings': [{'observation': 'Região 1 selecionada.', 'source': 'pipeline', 'region_ids': [1]}],
          'limitations': ['Cor não identifica a categoria.'], 'suggestions': ['Confira as bordas.']}


@pytest.fixture
def scene():
    rgb = np.zeros((100, 100, 3), dtype=np.uint8)
    rgb[20:80, 20:80] = (0, 200, 0)
    config = Config()
    return rgb, analyze(rgb, config), config


def gemini_response(answer=ANSWER, **extra):
    return {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': json.dumps(answer)}]}}],
            'usageMetadata': {'totalTokenCount': 90}, 'responseId': 'test-id', **extra}


def stub(monkeypatch, data, status=200):
    post = Mock(return_value=Mock(status_code=status, json=Mock(return_value=data)))
    monkeypatch.setattr('src.vlm.requests.post', post)
    return post


def test_gemini_sends_images_and_context_without_exporting_key(monkeypatch, scene):
    post = stub(monkeypatch, gemini_response())
    record = interpret(*scene, 'O que aparece?', Settings('Gemini', 'test-model', 'secret-test'))
    assert record['result'] == ANSWER
    assert 'secret-test' not in json.dumps(record)
    assert record['pipeline']['region_count'] == 1
    args = post.call_args.kwargs
    parts = args['json']['contents'][0]['parts']
    assert len([p for p in parts if 'inlineData' in p]) == 2
    assert args['headers']['x-goog-api-key'] == 'secret-test'
    assert args['timeout'] == (10, 45)
    assert not args['allow_redirects']
    assert args['json']['generationConfig']['responseMimeType'] == 'application/json'


def test_openai_output_and_store_false(monkeypatch, scene):
    post = stub(monkeypatch, {'status': 'completed', 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': json.dumps(ANSWER)}]}], 'usage': {'input_tokens': 80}})
    record = interpret(*scene, 'O que aparece?', Settings('OpenAI', 'test-model', 'secret-test'))
    assert record['result'] == ANSWER
    assert post.call_args.kwargs['json']['store'] is False
    assert post.call_args.kwargs['json']['text']['format']['strict'] is True


@pytest.mark.parametrize('status', [400, 401, 403, 404, 429, 500, 302])
def test_http_failure_is_safe_and_not_retried(monkeypatch, scene, status):
    post = stub(monkeypatch, {'error': 'SECRET echoed by remote'}, status)
    with pytest.raises(VLMError) as exc:
        interpret(*scene, 'Pergunta', Settings('Gemini', 'test-model', 'SECRET'))
    assert 'SECRET' not in str(exc.value)
    assert post.call_count == 1


@pytest.mark.parametrize('response', [
    {'candidates': []},
    {'candidates': [{'finishReason': 'MAX_TOKENS'}]},
    gemini_response({'summary': 'incompleto'}),
    gemini_response({**ANSWER, 'findings': [{'observation': 'Inventado', 'source': 'imagem', 'region_ids': [999]}]}),
    {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': 'não é json'}]}}]},
])
def test_invalid_answers_rejected(monkeypatch, scene, response):
    stub(monkeypatch, response)
    with pytest.raises(VLMError):
        interpret(*scene, 'Pergunta', Settings('Gemini', 'test-model', 'key'))


def test_timeout_and_missing_key(monkeypatch, scene):
    post = Mock(side_effect=requests.Timeout('secret remote details'))
    monkeypatch.setattr('src.vlm.requests.post', post)
    with pytest.raises(VLMError, match='Configure'):
        interpret(*scene, 'Pergunta', Settings('Gemini', 'test-model', ''))
    post.assert_not_called()
    with pytest.raises(VLMError, match='tempo de espera'):
        interpret(*scene, 'Pergunta', Settings('Gemini', 'test-model', 'key'))
    assert post.call_count == 1


def test_image_preparation_and_context_identity(scene):
    rgb, result, config = scene
    image = prepare_image(np.zeros((2000, 1000, 3), dtype=np.uint8))
    decoded = decode_image(base64.b64decode(image['data']))
    assert decoded.shape == (1280, 640, 3)
    identity = context_id(rgb, config)
    assert identity != context_id(rgb, replace(config, tolerance=15))
    assert request_id(identity, 'Gemini', 'm1', 'a') != request_id(identity, 'Gemini', 'm2', 'a')
    assert request_id(identity, 'Gemini', 'm1', 'a') != request_id(identity, 'Gemini', 'm1', 'b')


def test_settings_and_human_evaluation(tmp_path, monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.delenv('GEMINI_MODEL', raising=False)
    assert not get_settings('Gemini', tmp_path).api_key
    (tmp_path / '.streamlit').mkdir()
    (tmp_path / '.streamlit/secrets.toml').write_text('GEMINI_API_KEY = "file-key"')
    assert get_settings('Gemini', tmp_path).api_key == 'file-key'
    monkeypatch.setenv('GEMINI_API_KEY', 'env-key')
    assert get_settings('Gemini', tmp_path).api_key == 'env-key'
    stats = evaluation_summary([{'review': None}, {'review': {'classification': 'correta'}}, {'review': {'classification': 'alucinada'}}])
    assert stats['correct_fraction'] == .5
    assert stats['pending'] == 1
    assert evaluation_summary([])['correct_fraction'] is None
