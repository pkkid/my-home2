#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""The road: asphalt-road-worn, whose tar has worn off the stones, and asphalt-patch-gray, a younger patch.

    materials/asphalt-road-worn/make.py [id ...]"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
N, K = 2048, 1024; S = (N, N); PAD = 64


def stones(seed, sizes, flat):
    """Stones lying in tar, worn flat on top. Gives the height and what kind of stone lies where."""
    rng = np.random.default_rng(seed); height = np.zeros(S, np.float32); kind = np.zeros(S, np.float32); wob = 1 + 0.20 * cloud(S, K, seed + 1, 0.010, 0.0024, 0.8)
    for r0, r1, count in sizes:
        x, y = rng.integers(0, N, count), rng.integers(0, N, count); dot = np.full((N, N), 255, np.uint8); dot[y, x] = 0; dot = np.pad(dot, PAD, mode="wrap")
        d, lab = cv2.distanceTransformWithLabels(dot, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); m = lab.max() + 1; ids = np.zeros(m, np.int64); yy, xx = np.nonzero(dot == 0); ids[lab[yy, xx]] = ((yy - PAD) % N) * N + (xx - PAD) % N      # the same stone on both sides of the seam
        q = np.random.default_rng(seed + 5); R = q.uniform(r0, r1, N * N).astype(np.float32); T = q.normal(0, 1, N * N).astype(np.float32); lab = ids[lab[PAD:-PAD, PAD:-PAD]]; d = d[PAD:-PAD, PAD:-PAD]; rr = R[lab] * K
        dome = np.sqrt(np.clip(1 - (d * wob / rr) ** 2, 0, 1)); h = np.minimum(dome, flat) / flat * rr / K * 0.30; over = (h > height) & (dome > 0.08); height = np.where(over, h, height); kind = np.where(over, T[lab], kind)
    return height.astype(np.float32), ndimage.gaussian_filter(kind, 0.8, mode="wrap")


def road(mid, seed, tar, stone, warm, sizes, note, tarry):
    h, kind = stones(seed, sizes, 0.55); top = np.clip(h / np.percentile(h, 92), 0, 1.1); fine = cloud(S, K, seed + 7, 0.004, 0.001, 0.2); mott = cloud(S, K, seed + 8, 0.35, 0.03, 1.0); big = cloud(S, K, seed + 9, 1.2, 0.12, 1.2)
    a = np.clip(top * 1.15 - tarry + 0.05 * mott, 0, 1); body = mix(np.broadcast_to(rgb(stone), (*S, 3)), rgb(warm), step(-0.4, 1.8, kind)); c = mix(np.broadcast_to(rgb(tar), (*S, 3)), body, a)
    c = srgb(np.clip(lin(ndimage.gaussian_filter(c, (0.8, 0.8, 0), mode="wrap")) * np.exp(0.09 * np.clip(kind, -2, 2) * (top > 0.25) + 0.06 * fine + 0.055 * mott + 0.05 * big)[..., None], 0, 1)); save(mid, c.astype(np.float32), relief(h * 0.8 + 0.00012 * fine, K, 0.9), np.clip(0.90 - 0.07 * top + 0.02 * fine, 0, 1), (2, 2), note, texels=K, normal_strength=0.7, untile=1.9)


ALL = {"asphalt-road-worn": (61, "#565250", "#766f6a", "#7d706a", ((0.0028, 0.0046, 42000), (0.0015, 0.0028, 170000), (0.0009, 0.0016, 300000)), "Worn light gray asphalt with a touch of pink, the stones lie bare. Clean, no stains", 0.05),
       "asphalt-patch-gray": (81, "#3f3e40", "#676564", "#6e6562", ((0.0025, 0.0045, 60000), (0.0012, 0.0025, 200000)), "Younger, finer, slightly darker asphalt of a repaired strip in a road", 0.12)}
for k in sys.argv[1:] or ALL: road(k, *ALL[k])
