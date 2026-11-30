from io import BytesIO
import cv2
import numpy as np
import pytest
from PIL import Image
from src.pipeline import (Config, analyze, analyze_multicolor, crop_region,
                          decode_image, detect_dominant_colors, error_map,
                          hue_histogram, quality, segmentation_metrics)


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


def test_watershed_separates_touching_circles():
    rgb = np.zeros((200, 260, 3), dtype=np.uint8)
    cv2.circle(rgb, (90, 100), 42, (0, 220, 0), -1)
    cv2.circle(rgb, (165, 100), 42, (0, 220, 0), -1)
    merged = analyze(rgb, Config(blur=1, morphology=1, separate_touching=False))
    split = analyze(rgb, Config(blur=1, morphology=1, separate_touching=True))
    assert len(merged['objects']) == 1
    assert len(split['objects']) == 2
    assert split['distance_map'] is not None


def test_clahe_recovers_dark_object_and_geometry_fields():
    rgb = np.full((160, 160, 3), 12, dtype=np.uint8)
    cv2.circle(rgb, (80, 80), 32, (0, 42, 0), -1)
    without_clahe = analyze(rgb, Config(blur=1, morphology=1, value=55, clahe=False))
    with_clahe = analyze(rgb, Config(blur=1, morphology=1, value=55, clahe=True))
    assert len(without_clahe['objects']) == 0
    assert len(with_clahe['objects']) == 1
    obj = with_clahe['objects'][0]
    assert obj['forma'] == 'Círculo'
    assert obj['circularidade'] >= 0.8
    assert obj['perimetro_px'] > 0
    assert obj['solidez'] > 0.9


def test_metrics_error_map_crop_and_histogram():
    rgb = np.zeros((100, 100, 3), dtype=np.uint8)
    rgb[20:60, 20:60] = [0, 220, 0]
    res = analyze(rgb, Config(blur=1, morphology=1))
    ref = np.zeros((100, 100), dtype=np.uint8)
    ref[20:60, 30:70] = 255
    metrics = segmentation_metrics(res['mask'], ref)
    assert 0 < metrics['precision'] < 1
    assert 0 < metrics['recall'] < 1
    emap = error_map(rgb, res['mask'], ref)
    assert emap.shape == rgb.shape
    crop = crop_region(rgb, res['objects'][0], pad=5)
    assert crop.shape[0] > 40 and crop.shape[1] > 40
    hist = hue_histogram(rgb, bins=18)
    assert len(hist) == 18
    assert sum(row['percentual'] for row in hist) > 99.0


def test_auto_detect_colors_and_multicolor_analysis():
    rgb = np.full((180, 260, 3), 240, dtype=np.uint8)
    cv2.circle(rgb, (55, 90), 30, (0, 210, 0), -1)     # Verde
    cv2.circle(rgb, (130, 90), 30, (220, 20, 20), -1)  # Vermelho
    cv2.circle(rgb, (205, 90), 30, (20, 60, 220), -1)  # Azul
    colors = detect_dominant_colors(rgb)
    names = {c['nome'] for c in colors}
    assert {'Verde', 'Vermelho', 'Azul'}.issubset(names)
    multi = analyze_multicolor(rgb, Config(blur=1, morphology=1))
    assert len(multi['objects']) == 3
    assert {obj['cor'] for obj in multi['objects']} == {'Verde', 'Vermelho', 'Azul'}
