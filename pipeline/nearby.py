#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy python
"""For bl/walls.py: which points soften which, and which points light which texel of the smaller pictures the walls glow with.  nearby.py <folder> <light map folder:its size:size of the picture> ..."""
import pathlib, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
d = pathlib.Path(sys.argv[1]); P, N = (np.fromfile(d / f"{k}.f32", np.float32).reshape(-1, 3) for k in ("p", "n")); TURN, SOFT = 0.13, 0.2; tree = cKDTree(np.hstack([P, N * TURN]))
r, i = tree.query(np.hstack([P, N * TURN]), k=32, distance_upper_bound=SOFT * 1.8, workers=12); w = np.where(np.isfinite(r), np.exp(-(r / SOFT) ** 2 * 1.5), 0); i[i == len(P)] = 0; out = {"near": i.astype(np.int32), "w": (w / w.sum(1, keepdims=True)).astype(np.float32)}


def one(q):
    f, size, n = q.rsplit(":", 2); f, size, n = pathlib.Path(f), int(size), int(n); s = size // n; p, m = (np.fromfile(f / f"{k}.guide", np.float32).reshape(size, size, 3) for k in ("position", "normal")); m = m * 2 - 1
    good = (np.abs(np.linalg.norm(m, axis=-1) - 1) < 0.2) * np.where(np.fromfile(f / "hidden.guide", np.uint8).reshape(size, size) == 0, 1 + np.fromfile(f / "ao.guide", np.float32).reshape(size, size), 0)
    best = good.reshape(n, s, n, s).transpose(0, 2, 1, 3).reshape(n * n, s * s).argmax(1); y, x = np.divmod(np.arange(n * n), n); y, x = y * s + best // s, x * s + best % s; used = good[y, x] > 0; at = np.flatnonzero(used)      # the most open texel of the few that share one of the picture
    r, i = tree.query(np.hstack([p[y, x][at], m[y, x][at] * TURN]), k=4, workers=4); w = 1 / (r + 0.02) ** 2; place = np.zeros(n * n, np.int64); place[at] = np.arange(len(at)); fill = ndimage.distance_transform_edt(~used.reshape(n, n), return_distances=False, return_indices=True)
    return {f.name + "_at": place[np.ravel_multi_index(fill, (n, n)).ravel()].astype(np.int32), f.name + "_near": i.astype(np.int32), f.name + "_w": (w / w.sum(1, keepdims=True)).astype(np.float32)}


with ThreadPoolExecutor(4) as pool:
    for o in pool.map(one, sys.argv[2:]): out.update(o)
np.savez(d / "tables.npz", **out)
