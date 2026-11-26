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
    blurred = cv2.GaussianBlur(resized, (config.blur, config.blur), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_RGB2HSV)
    distance = np.abs(hsv[:, :, 0].astype(np.int16) - config.hue)
    distance = np.minimum(distance, 180 - distance)
    threshold = ((distance <= config.tolerance) &
                 (hsv[:, :, 1] >= config.saturation) &
                 (hsv[:, :, 2] >= config.value)).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (config.morphology,) * 2)
    cleaned = cv2.morphologyEx(threshold, cv2.MORPH_OPEN, kernel)
    cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)
    count, labels, stats, centers = cv2.connectedComponentsWithStats(cleaned, connectivity=8)
    sx, sy = width / w, height / h
    accepted = np.zeros(count, dtype=np.uint8)
    objects = []
    for index in range(1, count):
        x, y, bw, bh, area = stats[index]
        if area * sx * sy < config.min_area:
            continue
        accepted[index] = 255
        objects.append({'id': len(objects) + 1,
                        'box': [int(x * sx), int(y * sy),
                                min(width, int(np.ceil((x + bw) * sx))),
                                min(height, int(np.ceil((y + bh) * sy)))],
                        'center': [float(centers[index, 0] * sx), float(centers[index, 1] * sy)],
                        'area_estimada_px': round(float(area * sx * sy), 1)})
    mask = cv2.resize(accepted[labels], (width, height), interpolation=cv2.INTER_NEAREST)
    overlay = rgb.copy()
    selected = mask > 0
    overlay[selected] = ((1 - config.alpha) * rgb[selected] +
                         config.alpha * np.array([0, 220, 255])).astype(np.uint8)
    thickness = max(1, round(max(width, height) / 600))
    for obj in objects:
        x1, y1, x2, y2 = obj['box']
        cv2.rectangle(overlay, (x1, y1), (x2 - 1, y2 - 1), (255, 190, 0), thickness)
        cv2.circle(overlay, tuple(round(v) for v in obj['center']), thickness * 3, (255, 0, 140), -1)
        cv2.putText(overlay, str(obj['id']), (x1, max(16, y1 - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, max(.5, thickness * .5), (255, 190, 0), thickness)
    elapsed = (perf_counter() - start) * 1000
    return dict(resized=resized, blurred=blurred, threshold=threshold, cleaned=cleaned,
                mask=mask, overlay=overlay, objects=objects, latency_ms=elapsed,
                scale_xy=[sx, sy], original_size=[width, height])


def quality(predicted: np.ndarray, reference: np.ndarray) -> dict:
    if predicted.shape != reference.shape or predicted.ndim != 2:
        raise ValueError('As máscaras precisam ter as mesmas dimensões e um canal.')
    p, r = predicted > 0, reference > 0
    intersection = int(np.count_nonzero(p & r))
    union = int(np.count_nonzero(p | r))
    total = int(p.sum() + r.sum())
    return {'iou': intersection / union if union else 1.,
            'dice': 2 * intersection / total if total else 1.}


def png_bytes(array: np.ndarray) -> bytes:
    output = BytesIO()
    Image.fromarray(array).save(output, format='PNG')
    return output.getvalue()
