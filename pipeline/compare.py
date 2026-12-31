#!/usr/bin/env -S uv run --quiet --with numpy --with pillow python
"""Puts browser pictures beside Cycles references and measures the difference.

    pipeline/compare.py <scene> [shot ...]      writes build/<scene>/compare/<shot>.jpg
"""
import pathlib, sys
import numpy as np
from PIL import Image

root = pathlib.Path(__file__).resolve().parent.parent / "build" / sys.argv[1]
out = root / "compare"; out.mkdir(exist_ok=True)
for ref in sorted((root / "reference").glob("*.png")):
    web = root / "browser" / ref.name
    if (sys.argv[2:] and ref.stem not in sys.argv[2:]) or not web.exists():
        continue
    a, b = (np.asarray(Image.open(p).convert("RGB").resize((1600, 900))).astype(float) for p in (ref, web))
    small = [np.asarray(Image.fromarray(x.astype(np.uint8)).resize((160, 90), Image.BOX)).astype(float) for x in (a, b)]
    d = small[1] - small[0]
    diff = np.clip(128 + (b - a) * 2, 0, 255)
    Image.fromarray(np.vstack([np.hstack([a, b]), ]).astype(np.uint8)).resize((1600, 450), Image.LANCZOS).save(out / f"{ref.stem}.jpg", quality=92)
    Image.fromarray(diff.astype(np.uint8)).resize((800, 450)).save(out / f"{ref.stem}-diff.jpg", quality=88)
    print(f"{ref.stem:32} mean difference {np.abs(d).mean():5.1f} of 255   bias R {d[..., 0].mean():+5.1f} G {d[..., 1].mean():+5.1f} B {d[..., 2].mean():+5.1f}")
