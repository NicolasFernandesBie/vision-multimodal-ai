"""Vídeo contínuo: processamento local, rastreamento de centróides e seleção manual para IA."""
from collections import deque
from datetime import datetime, timezone
import json
import math
import os
from threading import Lock
from time import monotonic

import cv2
import numpy as np
import streamlit as st

from src.pipeline import analyze, png_bytes


class CentroidTracker:
    """Associa regiões entre quadros com suavização EMA e histórico de trajetória."""

    def __init__(self, max_distance: float = 80.0, max_missed: int = 8,
                 trail_len: int = 20, smoothing: float = 0.55):
        self._max_distance = max_distance
        self._max_missed = max_missed
        self._trail_len = trail_len
        self._smoothing = smoothing
        self._next_id = 1
        self._tracks: dict[int, dict] = {}

    def reset(self):
        self._next_id = 1
        self._tracks.clear()

    def update(self, centers: list[list[float]]) -> dict[int, list[tuple[int, int]]]:
        matched_tracks = set()
        matched_inputs = set()

        if self._tracks and centers:
            pairs = []
            for tid, track in self._tracks.items():
                tx, ty = track['pos']
                for idx, (cx, cy) in enumerate(centers):
                    dist = math.hypot(cx - tx, cy - ty)
                    if dist <= self._max_distance:
                        pairs.append((dist, tid, idx))
            pairs.sort(key=lambda item: item[0])
            for _, tid, idx in pairs:
                if tid in matched_tracks or idx in matched_inputs:
                    continue
                tx, ty = self._tracks[tid]['pos']
                cx, cy = centers[idx]
                sx = self._smoothing * cx + (1.0 - self._smoothing) * tx
                sy = self._smoothing * cy + (1.0 - self._smoothing) * ty
                self._tracks[tid]['pos'] = (sx, sy)
                self._tracks[tid]['missed'] = 0
                self._tracks[tid]['trail'].append((round(sx), round(sy)))
                matched_tracks.add(tid)
                matched_inputs.add(idx)

        for tid in list(self._tracks):
            if tid not in matched_tracks:
                self._tracks[tid]['missed'] += 1
                if self._tracks[tid]['missed'] > self._max_missed:
                    del self._tracks[tid]

        for idx, (cx, cy) in enumerate(centers):
            if idx not in matched_inputs:
                tid = self._next_id
                self._next_id += 1
                trail = deque([(round(cx), round(cy))], maxlen=self._trail_len)
                self._tracks[tid] = {'pos': (cx, cy), 'missed': 0, 'trail': trail}

        return {tid: list(track['trail']) for tid, track in self._tracks.items() if track['missed'] == 0}


class LiveCamera:
    """Estado por sessão; callback não acessa Streamlit nem provedores de IA."""

    def __init__(self, config):
        self._lock = Lock()
        self._config = config
        self._enabled = True
        self._latest = None
        self._times = deque(maxlen=30)
        self._error = None
        self._tracker = CentroidTracker()

    def configure(self, config):
        with self._lock:
            self._config = config
            self._enabled = True

    def stop(self):
        with self._lock:
            self._enabled = False
            self._latest = None
            self._times.clear()
            self._tracker.reset()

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

            trails = self._tracker.update([obj['center'] for obj in result['objects']])
            for tid, points in trails.items():
                if len(points) >= 2:
                    pts = np.array(points, dtype=np.int32).reshape((-1, 1, 2))
                    cv2.polylines(output, [pts], False, (255, 0, 140), 2, cv2.LINE_AA)
                px, py = points[-1]
                cv2.putText(output, f'T{tid}', (px + 6, max(44, py - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 0, 140), 1, cv2.LINE_AA)

            cv2.rectangle(output, (0, 0), (output.shape[1], 30), (24, 24, 27), -1)
            cv2.putText(output, f"Regioes: {len(result['objects'])} | Trilhas: {len(trails)} | {result['latency_ms']:.0f} ms | {fps:.1f} FPS",
                        (8, 21), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA)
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

    state = st.session_state.get('live_camera_state')
    if state is None:
        state = LiveCamera(config)
        st.session_state['live_camera_state'] = state
    state.configure(config)

    res_col, act_col, clr_col = st.columns([1, 1.2, 1], vertical_alignment='bottom')
    with res_col:
        resolution = st.selectbox('Resolução do vídeo', ['640 × 480', '1280 × 720'], key='live_resolution')
    width, height = (640, 480) if resolution == '640 × 480' else (1280, 720)

    try:
        ice_servers = json.loads(os.getenv('WEBRTC_ICE_SERVERS', '[]'))
        if not isinstance(ice_servers, list) or any(not isinstance(s, dict) or 'urls' not in s for s in ice_servers):
            raise ValueError
    except (ValueError, TypeError):
        st.error('WEBRTC_ICE_SERVERS inválido.')
        ice_servers = []

    with act_col:
        if st.button('Capturar quadro', key='select_live_frame', type='primary', width='stretch'):
            try:
                st.session_state['live_snapshot'] = state.snapshot()
            except ValueError as exc:
                st.warning(str(exc))
    with clr_col:
        if st.button('Limpar captura', key='clear_live_frame', width='stretch'):
            st.session_state.pop('live_snapshot', None)

    webrtc_streamer(
        key='colorcount-live', mode=WebRtcMode.SENDRECV,
        video_frame_callback=state.recv, on_video_ended=state.stop,
        media_stream_constraints={'video': {'width': {'ideal': width, 'max': 1280},
                                           'height': {'ideal': height, 'max': 720},
                                           'frameRate': {'ideal': 15, 'max': 24}}, 'audio': False},
        rtc_configuration={'iceServers': ice_servers}, async_processing=True,
    )

    snapshot = st.session_state.get('live_snapshot')
    if snapshot:
        st.caption(f"Quadro capturado ({snapshot['captured_at_utc'][:19].replace('T', ' ')} UTC).")
        return snapshot['image']
    return None
