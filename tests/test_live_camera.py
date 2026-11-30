from dataclasses import replace
from fractions import Fraction
from unittest.mock import Mock

import av
import numpy as np
import pytest

from src.live_camera import CentroidTracker, LiveCamera
from src.pipeline import Config, decode_image


def green_frame():
    rgb = np.zeros((120, 160, 3), dtype=np.uint8)
    rgb[40:100, 40:100] = (0, 200, 0)
    return rgb


def test_live_frame_preserves_timestamp_and_snapshot_is_original(monkeypatch):
    post = Mock(side_effect=AssertionError('Vídeo não pode consultar IA'))
    monkeypatch.setattr('requests.post', post)
    state = LiveCamera(Config())
    rgb = green_frame()
    frame = av.VideoFrame.from_ndarray(rgb, format='rgb24')
    frame.pts, frame.time_base = 9000, Fraction(1, 90000)
    output = state.recv(frame)
    assert output.pts == frame.pts
    assert output.time_base == frame.time_base
    assert not np.array_equal(output.to_ndarray(format='rgb24'), rgb)
    snapshot = state.snapshot()
    assert np.array_equal(decode_image(snapshot['image']), rgb)
    state.process(np.zeros_like(rgb))
    assert np.array_equal(decode_image(snapshot['image']), rgb)
    assert not np.array_equal(decode_image(state.snapshot()['image']), rgb)
    post.assert_not_called()


def test_stop_restart_and_stale_frame(monkeypatch):
    clock = [10.]
    monkeypatch.setattr('src.live_camera.monotonic', lambda: clock[0])
    state = LiveCamera(Config())
    with pytest.raises(ValueError, match='Nenhum quadro'):
        state.snapshot()
    state.process(green_frame())
    clock[0] = 14.
    with pytest.raises(ValueError, match='Nenhum quadro'):
        state.snapshot()
    state.stop()
    assert np.array_equal(state.process(green_frame()), green_frame())
    with pytest.raises(ValueError):
        state.snapshot()
    state.configure(Config())
    state.process(green_frame())
    assert state.snapshot()['image']


def test_live_parameters_update_and_bad_frame_does_not_crash():
    state = LiveCamera(Config())
    green = state.process(green_frame())
    state.configure(replace(Config(), hue=0))
    red = state.process(green_frame())
    assert not np.array_equal(green[40:], red[40:])
    invalid = np.zeros((10, 10), dtype=np.uint8)
    assert state.process(invalid) is invalid
    with pytest.raises(ValueError, match='Não foi possível'):
        state.snapshot()


def test_centroid_tracker_preserves_id_and_builds_trail():
    tracker = CentroidTracker(max_distance=40.0, smoothing=0.5)
    t1 = tracker.update([[50.0, 50.0]])
    t2 = tracker.update([[60.0, 50.0]])
    t3 = tracker.update([[70.0, 50.0]])
    assert list(t1.keys()) == [1]
    assert list(t2.keys()) == [1]
    assert list(t3.keys()) == [1]
    assert len(t3[1]) == 3
    assert t2[1][-1][0] == 55  # EMA 0.5 * 60 + 0.5 * 50
