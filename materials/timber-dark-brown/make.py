"""Rough timber with knots and drying cracks, grain along u: `timber-dark-brown` (stained, ridge beam of the nook) and `timber-raw-post`
(bare, aged fir, posts beside the garage doors). Grain from a CC0 veneer, knots and cracks are our own.
Run: uv run --with numpy --with scipy --with opencv-python-headless materials/timber-dark-brown/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

K = 1000; H, W = 1024, 2048; SIZE = (W / K, H / K); y, x = np.mgrid[0:H, 0:W].astype(np.float32)
wrap = lambda d, n: (d + n / 2) % n - n / 2


def timber(seed, knots, cracks, source):
    r = np.random.default_rng(seed); dy = cloud((H, W), K, seed, 1.0, 0.08, 1.6, 6) * 9; heart = np.zeros((H, W), np.float32); halo = np.zeros((H, W), np.float32); rings = np.zeros((H, W), np.float32)
    for _ in range(knots):
        cx, cy, s = r.uniform(0, W), r.uniform(0, H), r.uniform(6, 15); u, v = wrap(x - cx, W), wrap(y - cy, H); d = np.hypot(u / 1.35, v) / s * (1 + 0.10 * np.sin(np.arctan2(v, u) * 3 + r.uniform(0, 6)))
        dy += np.sign(v) * s * 1.25 * np.exp(-(u / (s * 3.6)) ** 2) * np.exp(-np.abs(v) / (s * 3.2))        # the grain flows around it
        heart = np.maximum(heart, step(1.15, 0.8, d)); halo = np.maximum(halo, np.exp(-np.maximum(d - 1, 0) * 1.1)); rings += np.where(d < 1.3, np.sin(d * 16) * step(1.3, 1.0, d), 0)
    g = veneer(source, 1.0, K); grain = at(g, y + dy, x); coarse = cloud((H, W), K, seed + 5, 0.10, 0.006, 0.9, 26); grain = 0.75 * grain + 0.45 * coarse
    split = np.zeros((H, W), np.float32)
    for _ in range(cracks):                                                                                # they follow the grain, thin at both ends
        cx, cy, length, wide = r.uniform(0, W), r.uniform(0, H), r.uniform(120, 620), r.uniform(0.7, 2.0); u = wrap(x - cx, W); t = np.clip(1 - np.abs(u) / (length / 2), 0, 1) ** 0.6
        line = cy + 3.5 * np.sin(u / 170 + r.uniform(0, 6)) + 1.3 * np.sin(u / 37 + r.uniform(0, 6)) + dy * 0.35; split = np.maximum(split, t * step(wide * 1.0 + 0.7, wide * 0.4, np.abs(wrap(y - line, H))) * (t > 0))
    return grain, heart, halo, rings, split


def make(mid, seed, stops, knot, crack, note, rough, source="oak_veneer_05", knots=9, cracks=26, saw=0.0):
    grain, heart, halo, rings, split = timber(seed, knots, cracks, source); tone = cloud((H, W), K, seed + 9, 1.0, 0.15, 1.5, 4)
    c = ramp(grain + 0.35 * tone - 0.55 * halo, stops, True); k = mix(rgb(knot), rgb(crack), np.clip(0.35 - 0.25 * rings, 0, 1)); c = mix(c, k, 0.86 * heart); c = mix(c, rgb(crack), 0.93 * split)
    marks = np.sin(x / K * 2 * np.pi * 156 + 1.5 * cloud((H, W), K, seed + 3, 0.5, 0.1)) * step(-0.4, 0.8, cloud((H, W), K, seed + 4, 0.6, 0.1)) if saw else 0
    h = 0.00012 * grain + 0.00010 * marks * saw - 0.0011 * split + 0.0002 * heart * rings + 0.0004 * cloud((H, W), K, seed + 6, 0.12, 0.02, 1.2, 5)
    save(mid, c, relief(h, K, 0.7), np.clip(rough + 0.05 * tone - 0.04 * grain + 0.2 * split - 0.06 * heart, 0, 1), SIZE, note, f"https://polyhaven.com/a/{source}, with our own knots and cracks", "CC0-1.0", 1000)


make("timber-dark-brown", 11, [(-1.8, "#1d120b"), (-0.6, "#3a2416"), (0.4, "#52341f"), (1.8, "#74502f")], "#1c0f08", "#0d0805", "Rough timber stained dark brown, knots and drying cracks, grain along u", 0.62)
make("timber-raw-post", 23, [(-1.8, "#35231a"), (-0.6, "#513828"), (0.4, "#6b4c37"), (1.8, "#8f6d50")], "#2a180f", "#1b110a", "Bare fir, aged brown, rough sawn, grain along u", 0.78, knots=12, cracks=30, saw=1.0)

# zinc on steel: faint flakes of slightly different gray, fine scuffs
k = 2560; n = 512; seeds = np.random.default_rng(4).uniform(0, n, (420, 2)); tile = np.concatenate([seeds + (a, b) for a in (-n, 0, n) for b in (-n, 0, n)])
from scipy.spatial import cKDTree
yy, xx = np.mgrid[0:n, 0:n]; warp = cloud((n, n), k, 2, 0.02, 0.002) * 3; near = cKDTree(tile).query(np.stack([yy + warp, xx - warp], -1).reshape(-1, 2))[1].reshape(n, n) % len(seeds); flake = np.random.default_rng(5).standard_normal(len(seeds))[near]
scuff = cloud((n, n), k, 7, 0.2, 0.0008, 0.5, 30); c = ramp(0.18 * ndimage.gaussian_filter(flake, 1.6, mode="wrap") + 0.35 * scuff + 0.4 * cloud((n, n), k, 9, 0.2, 0.03), [(-2, "#9ba0a3"), (0, "#b3b8bb"), (2, "#c8ccce")], True)
save("steel-galvanized", c, relief(0.000004 * scuff + 0.000006 * flake, k, 0.6), 0.30 + 0.02 * flake + 0.05 * scuff, (0.2, 0.2), "Zinc-coated steel with a faint spangle", texels=1400, metallic=1.0)
