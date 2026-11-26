"""Vídeo contínuo: processamento local e seleção manual de um quadro para a IA."""
from collections import deque
from datetime import datetime, timezone
import json
import os
from threading import Lock
from time import monotonic

import cv2
import streamlit as st

from src.pipeline import analyze, png_bytes


class LiveCamera:
    """Estado por sessão; callback não acessa Streamlit nem provedores de IA."""

    def __init__(self, config):
        self._lock = Lock()
        self._config = config
        self._enabled = True
        self._latest = None
        self._times = deque(maxlen=30)
        self._error = None

    def configure(self, config):
        with self._lock:
            self._config = config
            self._enabled = True

    def stop(self):
        with self._lock:
            self._enabled = False
            self._latest = None
            self._times.clear()

    def process(self, rgb):
        with self._lock:
            if not self._enabled:
                return rgb
            try:
                result = analyze(rgb, self._config)
            except (ValueError, cv2.error):
                self._latest = None
                self._error = 'Não foi possível processar este quadro. Reinicie a câmera ou reduza a resolução.'
                return rgb
            now = monotonic()
            self._times.append(now)
            fps = ((len(self._times) - 1) / (now - self._times[0])) if len(self._times) > 1 and now > self._times[0] else 0.
            self._latest = (rgb.copy(), datetime.now(timezone.utc).isoformat(), now)
            self._error = None
            output = result['overlay'].copy()
            cv2.rectangle(output, (0, 0), (output.shape[1], 30), (16, 43, 50), -1)
            cv2.putText(output, f"Regioes: {len(result['objects'])} | {result['latency_ms']:.0f} ms | {fps:.1f} FPS",
                        (8, 21), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1)
            return output

    def snapshot(self):
        with self._lock:
            if self._error:
                raise ValueError(self._error)
            if self._latest is None or monotonic() - self._latest[2] > 3:
                raise ValueError('Nenhum quadro recente disponível. Inicie a câmera e aguarde o vídeo aparecer.')
            return {'image': png_bytes(self._latest[0]), 'captured_at_utc': self._latest[1]}

    def recv(self, frame):
        import av
        output = av.VideoFrame.from_ndarray(self.process(frame.to_ndarray(format='rgb24')), format='rgb24')
        output.pts = frame.pts
        if frame.time_base is not None:
            output.time_base = frame.time_base
        return output


def render_live_camera(config):
    from streamlit_webrtc import WebRtcMode, webrtc_streamer

    st.subheader('Câmera ao vivo')
    st.caption('Inicie o vídeo para ver máscaras, caixas, contagem e FPS continuamente. Áudio desativado. A IA não recebe o vídeo.')
    state = st.session_state.get('live_camera_state')
    if state is None:
        state = LiveCamera(config)
        st.session_state['live_camera_state'] = state
    state.configure(config)
    resolution = st.selectbox('Resolução do vídeo', ['640 × 480', '1280 × 720'], key='live_resolution')
    width, height = (640, 480) if resolution == '640 × 480' else (1280, 720)
    try:
        ice_servers = json.loads(os.getenv('WEBRTC_ICE_SERVERS', '[]'))
        if not isinstance(ice_servers, list) or any(not isinstance(s, dict) or 'urls' not in s for s in ice_servers):
            raise ValueError
    except (ValueError, TypeError):
        st.error('WEBRTC_ICE_SERVERS inválido. Configure uma lista JSON de servidores ICE.')
        ice_servers = []
    st.caption('Para mudar a resolução, pare e reinicie o vídeo. Os ajustes de segmentação entram em vigor durante a transmissão.')
    webrtc_streamer(
        key='colorcount-live', mode=WebRtcMode.SENDRECV,
        video_frame_callback=state.recv, on_video_ended=state.stop,
        media_stream_constraints={'video': {'width': {'ideal': width, 'max': 1280},
                                           'height': {'ideal': height, 'max': 720},
                                           'frameRate': {'ideal': 15, 'max': 24}}, 'audio': False},
        rtc_configuration={'iceServers': ice_servers}, async_processing=True,
    )
    select, clear = st.columns(2)
    if select.button('Selecionar quadro para análise', key='select_live_frame', width='stretch'):
        try:
            st.session_state['live_snapshot'] = state.snapshot()
        except ValueError as exc:
            st.warning(str(exc))
    if clear.button('Descartar quadro selecionado', key='clear_live_frame', width='stretch'):
        st.session_state.pop('live_snapshot', None)
    st.caption('Se a câmera não abrir, confira a permissão do navegador e use localhost ou HTTPS. A opção Foto continua disponível. Em redes remotas, a conexão pode precisar de STUN/TURN.')
    snapshot = st.session_state.get('live_snapshot')
    if snapshot:
        st.info(f"Quadro selecionado em {snapshot['captured_at_utc']}. A análise abaixo usa esta imagem fixa; o vídeo continua ao vivo. Para enviar à IA, use Analisar com IA.")
        return snapshot['image']
    return None
