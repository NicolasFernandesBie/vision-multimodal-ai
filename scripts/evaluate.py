"""Execute da raiz: python -m scripts.evaluate."""
import json
import platform
from dataclasses import asdict
from pathlib import Path
from statistics import median
import cv2
import numpy as np
from src.pipeline import Config, analyze, decode_image, quality

ROOT = Path(__file__).resolve().parents[1]

def main():
    config = Config()
    rows = []
    for sample in json.loads((ROOT / 'data_samples/manifest.json').read_text()):
        rgb = decode_image((ROOT / 'data_samples' / sample['image']).read_bytes())
        truth = decode_image((ROOT / 'data_samples' / sample['mask']).read_bytes())[:, :, 0]
        analyze(rgb, config)  # aquecimento
        results = [analyze(rgb, config) for _ in range(10)]
        result = results[-1]
        times = [r['latency_ms'] for r in results]
        rows.append(dict(case=sample['image'], **quality(result['mask'], truth),
                         expected_count=sample['expected_count'], detected_count=len(result['objects']),
                         count_absolute_error=abs(sample['expected_count'] - len(result['objects'])),
                         latency_median_ms=median(times), latency_p95_ms=float(np.percentile(times, 95))))
    report = dict(dataset='Sintético autoral; não representa desempenho em fotos reais',
                  repetitions=10, warmup=1, config=asdict(config),
                  environment=dict(python=platform.python_version(), platform=platform.platform(),
                                   opencv=cv2.__version__, numpy=np.__version__), cases=rows)
    (ROOT / 'docs/metrics.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    for row in rows:
        print(f"{row['case']}: IoU={row['iou']:.3f}, contagem={row['detected_count']}/{row['expected_count']}, mediana={row['latency_median_ms']:.2f} ms")

if __name__ == '__main__':
    main()
