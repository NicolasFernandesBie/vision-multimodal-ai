from dataclasses import dataclass
from io import BytesIO
from time import perf_counter

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_PIXELS = 20_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


@dataclass(frozen=True)
class Config:
    hue: int = 60
    tolerance: int = 20
    saturation: int = 80
    value: int = 50
    min_area: int = 150  # pixels na imagem original
    max_side: int = 1000
    blur: int = 5
    morphology: int = 3
    alpha: float = 0.35
    clahe: bool = False
    separate_touching: bool = False

    def __post_init__(self):
        for name, lo, hi in [('hue', 0, 179), ('tolerance', 0, 90),
                             ('saturation', 0, 255), ('value', 0, 255),
                             ('min_area', 1, MAX_PIXELS), ('max_side', 64, 2000)]:
            value = getattr(self, name)
            if not isinstance(value, int) or not lo <= value <= hi:
                raise ValueError(f'Parâmetro inválido: {name}')
        if self.blur not in (1, 3, 5, 7, 9) or self.morphology not in (1, 3, 5, 7, 9):
            raise ValueError('Os kernels devem ser ímpares entre 1 e 9.')
        if not 0 <= self.alpha <= 1:
            raise ValueError('Transparência deve estar entre 0 e 1.')
        if not isinstance(self.clahe, bool) or not isinstance(self.separate_touching, bool):
            raise ValueError('Flags de pré-processamento devem ser booleanas.')


def decode_image(data: bytes) -> np.ndarray:
    if not data or len(data) > 25 * 1024 * 1024:
        raise ValueError('Envie uma imagem não vazia de até 25 MB.')
    try:
        with Image.open(BytesIO(data)) as source:
            if source.format not in ('JPEG', 'PNG', 'WEBP'):
                raise ValueError('Formato incompatível. Use JPEG, PNG ou WebP.')
            if source.width * source.height > MAX_PIXELS:
                raise ValueError('A imagem excede 20 milhões de pixels.')
            source = ImageOps.exif_transpose(source)
            rgba = source.convert('RGBA')
            background = Image.new('RGBA', rgba.size, 'white')
            background.alpha_composite(rgba)
            return np.array(background.convert('RGB'))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise ValueError('Não foi possível ler a imagem. Verifique se o arquivo é válido.') from exc


def _apply_clahe(rgb: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h_ch, s_ch, v_ch = cv2.split(hsv)
    v_gamma = np.clip(((v_ch.astype(np.float32) / 255.0) ** 0.55) * 255.0, 0, 255).astype(np.uint8)
    enhancer = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    merged = cv2.merge((h_ch, s_ch, enhancer.apply(v_gamma)))
    return cv2.cvtColor(merged, cv2.COLOR_HSV2RGB)


def _watershed_labels(cleaned: np.ndarray, bgr_or_rgb: np.ndarray):
    dist = cv2.distanceTransform(cleaned, cv2.DIST_L2, 5)
    max_dist = float(dist.max())
    if max_dist <= 0:
        count, labels = cv2.connectedComponents(cleaned, connectivity=8)
        return labels, np.zeros_like(cleaned)
    dist_vis = cv2.normalize(dist, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    dist_map = cv2.applyColorMap(dist_vis, cv2.COLORMAP_INFERNO)
    dist_map = cv2.cvtColor(dist_map, cv2.COLOR_BGR2RGB)
    # Picos locais via dilatação morfológica na transformada de distância
    peak_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    dilated = cv2.dilate(dist, peak_kernel)
    sure_fg = ((dist == dilated) & (dist > 0.35 * max_dist)).astype(np.uint8) * 255
    sure_fg = cv2.dilate(sure_fg, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    _, markers = cv2.connectedComponents(sure_fg, connectivity=8)
    markers = markers + 1
    sure_bg = cv2.dilate(cleaned, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    unknown = cv2.subtract(sure_bg, sure_fg)
    markers[unknown > 0] = 0
    ws = cv2.watershed(bgr_or_rgb.copy(), markers)
    labels = np.where((ws > 1) & (cleaned > 0), ws - 1, 0).astype(np.int32)
    return labels, dist_map


def _classify_shape(contour: np.ndarray, area: float, perimeter: float, bw: int, bh: int) -> str:
    if perimeter <= 0 or area <= 0:
        return 'Irregular'
    circularity = (4.0 * np.pi * area) / (perimeter * perimeter)
    approx = cv2.approxPolyDP(contour, 0.035 * perimeter, True)
    vertices = len(approx)
    ratio = bw / max(bh, 1)
    if circularity >= 0.80:
        return 'Círculo'
    if vertices == 3:
        return 'Triângulo'
    if vertices == 4:
        return 'Quadrado' if 0.85 <= ratio <= 1.15 else 'Retângulo'
    if 5 <= vertices <= 8 and circularity >= 0.65:
        return 'Polígono'
    return 'Irregular'


def _draw_label_badge(image: np.ndarray, text: str, x: int, y: int, scale: float, thickness: int):
    (tw, th), baseline = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    pad_x, pad_y = max(4, round(4 * scale)), max(3, round(3 * scale))
    h, w = image.shape[:2]
    bx1 = max(0, min(x, w - tw - 2 * pad_x - 1))
    by2 = max(th + 2 * pad_y, y - 3)
    by1 = max(0, by2 - th - 2 * pad_y)
    bx2 = min(w - 1, bx1 + tw + 2 * pad_x)
    cv2.rectangle(image, (bx1, by1), (bx2, by2), (24, 24, 27), -1)
    cv2.putText(image, text, (bx1 + pad_x, by2 - pad_y),
                cv2.FONT_HERSHEY_SIMPLEX, scale, (250, 250, 250), thickness, cv2.LINE_AA)


def analyze(rgb: np.ndarray, config: Config) -> dict:
    start = perf_counter()
    if (not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8 or
            rgb.ndim != 3 or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 1):
        raise ValueError('Esperada uma imagem RGB uint8 não vazia.')
    height, width = rgb.shape[:2]
    if height * width > MAX_PIXELS:
        raise ValueError('A imagem excede 20 milhões de pixels.')

    ratio = min(1., config.max_side / max(height, width))
    w, h = max(1, round(width * ratio)), max(1, round(height * ratio))
    resized = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA)
    enhanced = _apply_clahe(resized) if config.clahe else resized
    blurred = cv2.GaussianBlur(enhanced, (config.blur, config.blur), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_RGB2HSV)

    distance = np.abs(hsv[:, :, 0].astype(np.int16) - config.hue)
    distance = np.minimum(distance, 180 - distance)
    threshold = ((distance <= config.tolerance) &
                 (hsv[:, :, 1] >= config.saturation) &
                 (hsv[:, :, 2] >= config.value)).astype(np.uint8) * 255

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (config.morphology,) * 2)
    cleaned = cv2.morphologyEx(threshold, cv2.MORPH_OPEN, kernel)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)

    distance_map = None
    if config.separate_touching:
        labels, distance_map = _watershed_labels(cleaned, blurred)
        unique_ids = [int(i) for i in np.unique(labels) if i > 0]
    else:
        count, labels, _, _ = cv2.connectedComponentsWithStats(cleaned, connectivity=8)
        unique_ids = list(range(1, count))

    sx, sy = width / w, height / h
    scale_lin = (sx + sy) / 2.0
    accepted = np.zeros(int(labels.max()) + 1, dtype=np.uint8)
    objects = []
    contours_orig = []

    for label_id in unique_ids:
        region_mask = (labels == label_id).astype(np.uint8) * 255
        area_small = int(np.count_nonzero(region_mask))
        area_orig = area_small * sx * sy
        if area_orig < config.min_area:
            continue
        ys, xs = np.nonzero(region_mask)
        x, y = int(xs.min()), int(ys.min())
        bw, bh = int(xs.max() - x + 1), int(ys.max() - y + 1)
        cx, cy = float(xs.mean() * sx), float(ys.mean() * sy)

        cnts, _ = cv2.findContours(region_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        main_cnt = max(cnts, key=cv2.contourArea) if cnts else None
        if main_cnt is not None and len(main_cnt) >= 3:
            perim_small = float(cv2.arcLength(main_cnt, True))
            hull_area = float(cv2.contourArea(cv2.convexHull(main_cnt)))
            circularity = min(1.0, (4.0 * np.pi * area_small) / (perim_small * perim_small)) if perim_small > 0 else 0.0
            solidity = min(1.0, area_small / hull_area) if hull_area > 0 else 0.0
            shape = _classify_shape(main_cnt, area_small, perim_small, bw, bh)
            cnt_scaled = main_cnt.astype(np.float64)
            cnt_scaled[:, 0, 0] *= sx
            cnt_scaled[:, 0, 1] *= sy
            contours_orig.append(np.round(cnt_scaled).astype(np.int32))
        else:
            perim_small, circularity, solidity, shape = 0.0, 0.0, 0.0, 'Irregular'

        accepted[label_id] = 255
        objects.append({
            'id': len(objects) + 1,
            'forma': shape,
            'box': [int(x * sx), int(y * sy),
                    min(width, int(np.ceil((x + bw) * sx))),
                    min(height, int(np.ceil((y + bh) * sy)))],
            'center': [round(cx, 1), round(cy, 1)],
            'area_estimada_px': round(float(area_orig), 1),
            'perimetro_px': round(perim_small * scale_lin, 1),
            'circularidade': round(float(circularity), 2),
            'solidez': round(float(solidity), 2),
        })

    mask = cv2.resize(accepted[labels], (width, height), interpolation=cv2.INTER_NEAREST)
    overlay = rgb.copy()
    selected = mask > 0
    overlay[selected] = ((1 - config.alpha) * rgb[selected] +
                         config.alpha * np.array([0, 220, 255])).astype(np.uint8)

    thickness = max(1, round(max(width, height) / 600))
    if contours_orig:
        cv2.drawContours(overlay, contours_orig, -1, (0, 230, 255), max(1, thickness), cv2.LINE_AA)
    for obj in objects:
        x1, y1, x2, y2 = obj['box']
        cv2.rectangle(overlay, (x1, y1), (x2 - 1, y2 - 1), (255, 190, 0), thickness)
        cv2.circle(overlay, tuple(round(v) for v in obj['center']), thickness * 3, (255, 0, 140), -1)
        label_txt = f"#{obj['id']} {obj['forma']}"
        _draw_label_badge(overlay, label_txt, x1, y1, max(.45, thickness * .45), thickness)

    elapsed = (perf_counter() - start) * 1000
    return dict(resized=resized, enhanced=enhanced, blurred=blurred, threshold=threshold,
                cleaned=cleaned, distance_map=distance_map, mask=mask, overlay=overlay,
                objects=objects, latency_ms=elapsed, scale_xy=[sx, sy], original_size=[width, height])


def quality(predicted: np.ndarray, reference: np.ndarray) -> dict:
    if predicted.shape != reference.shape or predicted.ndim != 2:
        raise ValueError('As máscaras precisam ter as mesmas dimensões e um canal.')
    p, r = predicted > 0, reference > 0
    intersection = int(np.count_nonzero(p & r))
    union = int(np.count_nonzero(p | r))
    total = int(p.sum() + r.sum())
    return {'iou': intersection / union if union else 1.,
            'dice': 2 * intersection / total if total else 1.}


def segmentation_metrics(predicted: np.ndarray, reference: np.ndarray) -> dict:
    base = quality(predicted, reference)
    p, r = predicted > 0, reference > 0
    tp = int(np.count_nonzero(p & r))
    fp = int(np.count_nonzero(p & ~r))
    fn = int(np.count_nonzero(~p & r))
    precision = tp / (tp + fp) if (tp + fp) else (1.0 if fn == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) else (1.0 if fp == 0 else 0.0)
    return {**base, 'precision': precision, 'recall': recall, 'tp': tp, 'fp': fp, 'fn': fn}


def error_map(rgb: np.ndarray, predicted: np.ndarray, reference: np.ndarray) -> np.ndarray:
    if predicted.shape != reference.shape or predicted.ndim != 2:
        raise ValueError('As máscaras precisam ter as mesmas dimensões e um canal.')
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    canvas = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    p, r = predicted > 0, reference > 0
    tp, fp, fn = p & r, p & ~r, ~p & r
    canvas[tp] = (0.45 * canvas[tp] + 0.55 * np.array([34, 197, 94])).astype(np.uint8)
    canvas[fp] = (0.35 * canvas[fp] + 0.65 * np.array([239, 68, 68])).astype(np.uint8)
    canvas[fn] = (0.35 * canvas[fn] + 0.65 * np.array([59, 130, 246])).astype(np.uint8)
    return canvas


def crop_region(rgb: np.ndarray, obj: dict, pad: int = 16) -> np.ndarray:
    h, w = rgb.shape[:2]
    x1, y1, x2, y2 = obj['box']
    return rgb[max(0, y1 - pad):min(h, y2 + pad), max(0, x1 - pad):min(w, x2 + pad)].copy()


def hue_histogram(rgb: np.ndarray, bins: int = 36) -> list[dict]:
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    # Ignora pixels quase neutros (baixa saturação/brilho) para destacar cores reais da cena
    chromatic = hsv[(hsv[:, :, 1] >= 35) & (hsv[:, :, 2] >= 25), 0]
    counts, edges = np.histogram(chromatic, bins=bins, range=(0, 180))
    total = int(counts.sum()) or 1
    return [{'matiz': int((edges[i] + edges[i + 1]) / 2), 'percentual': round(100.0 * int(counts[i]) / total, 2)}
            for i in range(bins)]


def _hue_name(hue: int) -> str:
    if hue < 10 or hue >= 170:
        return 'Vermelho'
    if hue < 22:
        return 'Laranja'
    if hue < 38:
        return 'Amarelo'
    if hue < 78:
        return 'Verde'
    if hue < 100:
        return 'Ciano'
    if hue < 132:
        return 'Azul'
    if hue < 155:
        return 'Roxo'
    return 'Rosa'


def detect_dominant_colors(rgb: np.ndarray, max_colors: int = 5,
                           min_saturation: int = 60, min_value: int = 40) -> list[dict]:
    """Localiza cores cromáticas dominantes via K-Means no espaço HSV circular (100% local)."""
    if (not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8 or
            rgb.ndim != 3 or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 1):
        raise ValueError('Esperada uma imagem RGB uint8 não vazia.')
    h, w = rgb.shape[:2]
    scale = min(1.0, 240.0 / max(h, w))
    small = cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    mask = (hsv[:, :, 1] >= min_saturation) & (hsv[:, :, 2] >= min_value)
    pixels_hsv = hsv[mask]
    pixels_rgb = small[mask]
    if len(pixels_hsv) < 20:
        return []

    # Amostragem determinística para manter latência baixa (<15 ms)
    if len(pixels_hsv) > 8000:
        step = len(pixels_hsv) // 8000
        pixels_hsv = pixels_hsv[::step]
        pixels_rgb = pixels_rgb[::step]

    angles = pixels_hsv[:, 0].astype(np.float32) * (2.0 * np.pi / 180.0)
    features = np.column_stack([
        np.cos(angles) * 1.5,
        np.sin(angles) * 1.5,
        pixels_hsv[:, 1].astype(np.float32) / 255.0 * 0.4,
        pixels_hsv[:, 2].astype(np.float32) / 255.0 * 0.2,
    ]).astype(np.float32)

    k = min(max_colors, max(1, len(np.unique(pixels_hsv[:, 0] // 8))))
    cv2.setRNGSeed(42)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 25, 0.2)
    _, labels, _ = cv2.kmeans(features, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    labels = labels.ravel()
    total = float(len(labels))

    raw = []
    for cid in range(k):
        idx = labels == cid
        count = int(np.count_nonzero(idx))
        if count / total < 0.03:
            continue
        ang = pixels_hsv[idx, 0].astype(np.float32) * (2.0 * np.pi / 180.0)
        mean_angle = np.arctan2(np.sin(ang).mean(), np.cos(ang).mean())
        hue = int(round((mean_angle % (2.0 * np.pi)) * 180.0 / (2.0 * np.pi))) % 180
        mean_rgb = np.round(pixels_rgb[idx].mean(axis=0)).astype(int)
        raw.append({
            'hue': hue,
            'count': count,
            'rgb': [int(mean_rgb[0]), int(mean_rgb[1]), int(mean_rgb[2])],
        })

    # Funde clusters com matiz muito próximo (< 15 graus OpenCV)
    raw.sort(key=lambda item: item['count'], reverse=True)
    merged = []
    for item in raw:
        match = None
        for existing in merged:
            dist = abs(existing['hue'] - item['hue'])
            if min(dist, 180 - dist) < 15:
                match = existing
                break
        if match is not None:
            match['count'] += item['count']
        else:
            merged.append(dict(item))

    merged.sort(key=lambda item: item['count'], reverse=True)
    results = []
    for item in merged[:max_colors]:
        r, g, b = item['rgb']
        results.append({
            'nome': _hue_name(item['hue']),
            'hue': item['hue'],
            'hex': f'#{r:02X}{g:02X}{b:02X}',
            'rgb': item['rgb'],
            'percentual': round(100.0 * item['count'] / total, 1),
        })
    return results


def analyze_multicolor(rgb: np.ndarray, config: Config, max_colors: int = 5) -> dict:
    """Detecta automaticamente as cores dominantes e segmenta todas na mesma imagem (sem IA externa)."""
    start = perf_counter()
    detected = detect_dominant_colors(rgb, max_colors=max_colors,
                                      min_saturation=config.saturation, min_value=config.value)
    if not detected:
        res = analyze(rgb, config)
        res['detected_colors'] = []
        return res

    height, width = rgb.shape[:2]
    combined_mask = np.zeros((height, width), dtype=np.uint8)
    overlay = rgb.copy()
    all_objects = []
    base_res = None
    thickness = max(1, round(max(width, height) / 600))

    for color_info in detected:
        sub_cfg = Config(
            hue=color_info['hue'], tolerance=min(config.tolerance, 14),
            saturation=config.saturation, value=config.value,
            min_area=config.min_area, max_side=config.max_side,
            blur=config.blur, morphology=config.morphology,
            alpha=config.alpha, clahe=config.clahe,
            separate_touching=config.separate_touching,
        )
        sub = analyze(rgb, sub_cfg)
        if base_res is None:
            base_res = sub
        color_rgb = np.array(color_info['rgb'], dtype=np.uint8)
        sel = sub['mask'] > 0
        combined_mask[sel] = 255
        overlay[sel] = ((1.0 - config.alpha) * overlay[sel] + config.alpha * color_rgb).astype(np.uint8)

        col_tuple = tuple(int(c) for c in color_info['rgb'])
        for obj in sub['objects']:
            obj_copy = dict(obj)
            obj_copy['id'] = len(all_objects) + 1
            obj_copy['cor'] = color_info['nome']
            obj_copy['cor_hex'] = color_info['hex']
            all_objects.append(obj_copy)
            x1, y1, x2, y2 = obj_copy['box']
            cv2.rectangle(overlay, (x1, y1), (x2 - 1, y2 - 1), col_tuple, thickness)
            cv2.circle(overlay, tuple(round(v) for v in obj_copy['center']), thickness * 3, (255, 0, 140), -1)
            _draw_label_badge(overlay, f"#{obj_copy['id']} {color_info['nome']}", x1, y1, max(.45, thickness * .45), thickness)

    elapsed = (perf_counter() - start) * 1000
    return dict(
        resized=base_res['resized'], enhanced=base_res['enhanced'], blurred=base_res['blurred'],
        threshold=base_res['threshold'], cleaned=base_res['cleaned'],
        distance_map=base_res['distance_map'], mask=combined_mask, overlay=overlay,
        objects=all_objects, latency_ms=elapsed, scale_xy=base_res['scale_xy'],
        original_size=[width, height], detected_colors=detected,
    )


def png_bytes(array: np.ndarray) -> bytes:
    output = BytesIO()
    Image.fromarray(array).save(output, format='PNG')
    return output.getvalue()
