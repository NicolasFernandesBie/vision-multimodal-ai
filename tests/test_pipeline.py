from io import BytesIO
import numpy as np
import pytest
from PIL import Image
from src.pipeline import Config, analyze, decode_image, quality


def test_red_wrap_and_original_coordinates():
    rgb = np.zeros((200, 400, 3), dtype=np.uint8)
    rgb[40:160, 100:300] = [255, 0, 10]
    result = analyze(rgb, Config(hue=0, tolerance=5, max_side=100, blur=1, morphology=1))
    assert len(result['objects']) == 1
    assert result['objects'][0]['box'] == [100, 40, 300, 160]
    assert result['mask'].shape == (200, 400)
    assert quality(result['mask'], rgb[:, :, 0])['iou'] == 1


def test_area_filter_and_empty():
    rgb = np.zeros((100, 100, 3), dtype=np.uint8)
    rgb[10:12, 10:12] = [0, 255, 0]
    assert analyze(rgb, Config(blur=1, morphology=1))['objects'] == []


def test_quality_known_overlap_and_empty():
    assert quality(np.array([[1, 1, 0]]), np.array([[0, 1, 1]])) == {'iou': 1/3, 'dice': .5}
    assert quality(np.zeros((2, 2)), np.zeros((2, 2)))['iou'] == 1
    with pytest.raises(ValueError):
        quality(np.zeros((2, 2)), np.zeros((3, 3)))


def test_invalid_and_alpha_input():
    with pytest.raises(ValueError):
        decode_image(b'not an image')
    data = BytesIO()
    Image.new('RGBA', (2, 2), (0, 0, 0, 0)).save(data, format='PNG')
    assert (decode_image(data.getvalue()) == 255).all()
    with pytest.raises(ValueError):
        Config(tolerance=100)


def test_touching_objects_limitation():
    rgb = np.zeros((100, 100, 3), dtype=np.uint8)
    rgb[10:40, 10:40] = [0, 255, 0]
    rgb[30:60, 30:60] = [0, 255, 0]
    assert len(analyze(rgb, Config(blur=1, morphology=1))['objects']) == 1
