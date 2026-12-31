#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with numba --with opencv-python-headless python
"""Packs light from bl/live.py for the browser, one map at a time, as pack.py does for the whole house.
Reads lines "<atlas> <layer>", writes build/house/live/<atlas>/<layer>.light, and answers with the same line. A line with only an atlas gets everything ready for it. web/tools/furniture-plugin.mjs runs it."""
import json, os, pathlib, sys
import numpy as np
from scipy import ndimage
from lightcodec import encode
from pack import DENSE, ROOT, Smoother, half, whole

SRC = ROOT / "build/house"; LIVE = pathlib.Path(os.environ.get("FURNITURE_ROOT", ROOT)) / "build/house/live"; cfg = json.loads((SRC / "scene.json").read_text()); smooth, tops = {}, {}


def top(f):
    if f not in tops: tops[f] = float(np.percentile(np.fromfile(f, np.float16)[::7].astype(np.float32), 99.9))
    return tops[f]


def usual(layer, atlas):
    day, plus, _ = layer.partition("+")
    if day.startswith("day-"): return top(SRC / "lightmaps" / atlas / f"{day}.rgb16f") if plus else 0
    return max((top(p) for a in cfg["atlases"] if (p := SRC / "lightmaps" / a / f"{layer}.rgb16f").exists()), default=1)


print("ready", flush=True)
for line in sys.stdin:
    atlas, layer = (line.split() + [""])[:2]; size = cfg["atlases"][atlas]; f = LIVE / atlas / f"{layer}.rgb16f"
    if atlas not in smooth: smooth.clear(); smooth[atlas] = Smoother(SRC / "lightmaps" / atlas, size, 1 / cfg["texels"][atlas])
    if not layer: continue                                         # only getting ready
    try:
        key = f.with_suffix(".key").read_text(); s = smooth[atlas]; much = usual(layer, atlas); weak = cfg["texels"][atlas] > DENSE or top(SRC / "lightmaps" / atlas / f"{layer}.rgb16f") < 0.12 * much
        rgb = s(np.fromfile(f, np.float16).reshape(size, size, 3).astype(np.float32))[::-1]; rgb, used = half(rgb, s.used[::-1]) if weak else (rgb, s.used[::-1])
        whole(f.with_suffix(".light"), encode(rgb, ndimage.binary_dilation(used, iterations=2), day=layer.startswith("day-"))); f.with_suffix(".packed").write_text(key); print(atlas, layer, flush=True)
    except FileNotFoundError: pass                                 # the furniture went back to its old place meanwhile
