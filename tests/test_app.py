from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_default_demo_and_no_detection():
    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception
    assert app.metric[0].value == '3'
    app.selectbox(key='sample').select(4).run()
    assert not app.exception
    assert app.metric[0].value == '0'
    assert len(app.warning) == 1


def test_upload_and_camera_wait_for_input(monkeypatch):
    import streamlit_webrtc
    # AppTest não implementa o gerenciador de sessões usado pelo componente WebRTC.
    monkeypatch.setattr(streamlit_webrtc, 'webrtc_streamer', lambda **kwargs: None)
    app = AppTest.from_file(APP).run(timeout=30)
    app.radio[0].set_value('Arquivo').run()
    assert not app.exception
    assert not app.metric
    app.radio[0].set_value('Câmera').run()
    assert not app.exception
    assert not app.metric


def test_vlm_requires_explicit_action_and_reuses_session_result(monkeypatch):
    from unittest.mock import Mock
    from src.vlm import Settings
    from tests.test_vlm import gemini_response
    post = Mock(return_value=Mock(status_code=200, json=Mock(return_value=gemini_response())))
    monkeypatch.setattr('src.vlm.requests.post', post)
    monkeypatch.setattr('src.ui.get_settings', lambda provider, root: Settings(provider, 'test-model', 'test-key'))
    app = AppTest.from_file(APP).run(timeout=30)
    assert not app.exception
    assert app.button(key='run_vlm').disabled
    post.assert_not_called()
    app.checkbox[0].check().run()
    app.button(key='run_vlm').click().run()
    assert not app.exception
    assert post.call_count == 1
    app.button(key='run_vlm').click().run()
    assert post.call_count == 1
    app.selectbox(key='color_mode').select('Amarelo').run()
    assert post.call_count == 1
    assert app.button(key='run_vlm').disabled
    assert 'As respostas anteriores' in ' '.join(c.value for c in app.caption)


def test_live_selection_is_manual_and_does_not_send_to_ai(monkeypatch):
    from unittest.mock import Mock
    import streamlit_webrtc
    import av
    from tests.test_live_camera import green_frame

    def fake_streamer(**kwargs):
        assert kwargs['media_stream_constraints']['audio'] is False
        kwargs['video_frame_callback'](av.VideoFrame.from_ndarray(green_frame(), format='rgb24'))

    monkeypatch.setattr(streamlit_webrtc, 'webrtc_streamer', fake_streamer)
    post = Mock(side_effect=AssertionError('Nenhuma análise de IA foi solicitada'))
    monkeypatch.setattr('src.vlm.requests.post', post)
    app = AppTest.from_file(APP).run(timeout=30)
    app.radio[0].set_value('Câmera').run()
    assert not app.exception
    assert not app.metric
    app.button(key='select_live_frame').click().run()
    assert not app.exception
    assert app.metric[0].value == '1'
    assert app.button(key='run_vlm').disabled  # envio ainda não autorizado
    app.button(key='clear_live_frame').click().run()
    assert not app.exception
    assert not app.metric
    app.radio(key='camera_mode').set_value('Foto').run()
    assert not app.exception
    post.assert_not_called()
