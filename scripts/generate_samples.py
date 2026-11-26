"""Gera dados autorais determinísticos e máscaras exatas, sem serviços externos."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / 'data_samples'
ROOT.mkdir(exist_ok=True)
manifest = []
for name, title, description in [
    ('baseline', '01 • Objetos separados', 'Cena sintética: três objetos verdes e dois distratores. Referência exata; não é fotografia.'),
    ('noise', '02 • Ruído de aquisição', 'Mesma cena com ruído gaussiano determinístico para testar a suavização.'),
    ('touching', '03 • Falha: objetos encostados', 'Três objetos verdes, dois encostados. A segmentação por componentes tende a subcontar.'),
    ('dark', '04 • Falha: baixa iluminação', 'Um objeto verde está abaixo do brilho mínimo padrão; a referência ainda inclui os três.'),
    ('empty', '05 • Sem objetos verdes', 'Somente distratores: avalia o comportamento sem detecções.')]:
    image = Image.new('RGB', (800, 500), (238, 236, 227))
    mask = Image.new('L', image.size, 0)
    draw, truth = ImageDraw.Draw(image), ImageDraw.Draw(mask)
    if name != 'empty':
        boxes = [(80, 80, 210, 210), (320, 100, 470, 230), (560, 260, 720, 400)]
        if name == 'touching':
            boxes[1] = (190, 80, 340, 210)
        for i, box in enumerate(boxes):
            draw.ellipse(box, fill=(8, 30, 8) if name == 'dark' and i == 2 else (35, 180, 55))
            truth.ellipse(box, fill=255)
    draw.rectangle((70, 310, 230, 420), fill=(210, 45, 40))
    draw.ellipse((560, 60, 700, 190), fill=(40, 65, 210))
    if name == 'noise':
        array = np.asarray(image).astype(float)
        array += np.random.default_rng(2026).normal(0, 22, array.shape)
        image = Image.fromarray(array.clip(0, 255).astype('uint8'))
    image.save(ROOT / f'{name}.png')
    mask.save(ROOT / f'{name}_mask.png')
    manifest.append(dict(image=f'{name}.png', mask=f'{name}_mask.png', title=title,
                         description=description, expected_count=0 if name == 'empty' else 3))
(ROOT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
