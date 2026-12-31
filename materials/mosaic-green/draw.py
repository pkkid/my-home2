"""Mosaic of broken green glass with amber leaves, seamless around. uv run -q --with numpy --with pillow --with scipy materials/mosaic-green/draw.py"""
import pathlib, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).parent; N = 1024; r = np.random.default_rng(5); K = 34
g = np.stack(np.meshgrid(np.arange(K), np.arange(K)), -1).reshape(-1, 2); p = ((g + .5 + r.uniform(-.36, .36, g.shape)) / K) % 1; T = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); own = np.tile(np.arange(len(p)), 9)
y, x = np.mgrid[0:N, 0:N] / N; d, i = cKDTree(T).query(np.stack([x, y], -1).reshape(-1, 2), k=2); d = d.reshape(N, N, 2); c = own[i[:, 0]].reshape(N, N)
def leaf(q):
    out = np.zeros(len(q), bool)
    for k in range(4): u, v = (q[:, 0] - (k + .5) / 4 + .5) % 1 - .5, q[:, 1] - .5; w = .075 * np.sin(np.pi * np.clip((v + .30) / .60, 0, 1)) ** .8; out |= (abs(u) < w) & (abs(v) < .30)
    return out
green = np.array([[74, 98, 84], [92, 114, 96], [58, 82, 74], [112, 126, 100], [84, 104, 104.]]); amber = np.array([[128, 62, 34], [150, 80, 40], [104, 46, 30.]]); L = leaf(p); col = np.where(L[:, None], amber[r.integers(0, 3, len(p))], green[r.integers(0, 5, len(p))]) * r.uniform(.88, 1.12, (len(p), 1))
edge = np.clip((d[..., 1] - d[..., 0]) * K / .16, 0, 1)[..., None]; a = col[c] * edge + np.array([52, 48, 42.]) * (1 - edge); Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(HERE / "color.jpg", quality=93)
