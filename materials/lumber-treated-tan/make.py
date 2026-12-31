"""Sawn softwood for outdoors and for bare framing, drawn by cutting a noisy log. The picture holds seven board faces, each 0.1463 m wide, stacked along v; grain along u.
Every board face must lie inside one of them, so that no growth ring runs from one board into the next (assets/yard-kit does this).
Writes lumber-treated-tan, timber-landscape-brown, lumber-spruce, and plywood-fir.
Run: uv run -q --with numpy --with scipy --with opencv-python-headless materials/lumber-treated-tan/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

K = 1000; H, W = 1022, 2048; N = 7; S = H // N; SIZE = (W / K, H / K); SELF = "lumber-treated-tan"


def wander(n, seed, big, amount):
    """A slow line that ends where it began."""
    f = np.fft.rfft(np.random.default_rng(seed).standard_normal(n)); q = np.arange(len(f)); f *= np.exp(-(q / big) ** 2); f[0] = 0; a = np.fft.irfft(f, n); return (a / a.std() * amount).astype(np.float32)


def board(seed, knots, cracks, ring, flat):
    """One sawn face: how late in its growth year each point is (0 to 1), knots, halo around them, drying cracks."""
    r = np.random.default_rng(seed); y, x = np.mgrid[0:S, 0:W].astype(np.float32); y = y - S / 2; dy = np.zeros((S, W), np.float32); dep = np.zeros((S, W), np.float32); heart = np.zeros((S, W), np.float32); halo = np.zeros((S, W), np.float32); rings = np.zeros((S, W), np.float32)
    for k in range(knots):
        cx, cy, s = (k + r.uniform(0.15, 0.85)) / knots * W, r.uniform(-0.42, 0.42) * S, r.uniform(4.5, 11.5); u = (x - cx + W / 2) % W - W / 2; v = y - cy; an = np.arctan2(v, u); d = np.hypot(u / r.uniform(1.0, 1.5), v) / s * (1 + 0.07 * np.sin(an * 3 + r.uniform(0, 6)) + 0.05 * np.sin(an * 5 + r.uniform(0, 6)))
        dy += np.sign(v) * s * 1.5 * np.exp(-(u / (s * 4.2)) ** 2) * np.exp(-np.abs(v) / (s * 2.6)) * np.minimum(1, np.abs(v) / (s * 0.5)); heart = np.maximum(heart, step(1.10, 0.90, d)); halo = np.maximum(halo, np.exp(-np.maximum(d - 1, 0) * 1.4)); rings += np.where(d < 1.2, np.sin(d * 13 + 1.0 * np.sin(an * 2)) * step(1.2, 0.95, d), 0)
    deep, off = flat * r.uniform(0.7, 1.3), r.uniform(-0.35, 0.35) * S          # how far the heart of the tree lies under the face, and beside its middle
    px, py = wander(W, seed + 1, 2.2, 7), wander(W, seed + 2, 2.6, 0.30 * deep); slow = cloud((S, W), K, seed + 3, 0.7, 0.10, 1.6, 9) * 1.6; fine = cloud((S, W), K, seed + 4, 0.25, 0.012, 0.8, 30) * 0.32
    rad = np.hypot(y - dy - off - px, deep + py + slow) + fine; warp = np.interp(rad, np.linspace(0, 600, 160), np.cumsum(np.maximum(0.45, 1 + 0.38 * r.standard_normal(160))) * 600 / 160)      # some years were good, some dry
    t = (warp / ring) % 1; late = step(0.30, 0.86, t) * step(1.0, 0.94, t); fibre = cloud((S, W), K, seed + 5, 0.12, 0.0008, 0.45, 60)
    split = np.zeros((S, W), np.float32)
    for _ in range(cracks):
        cx, cy, length, wide = r.uniform(0, W), r.uniform(-0.45, 0.45) * S, r.uniform(90, 480), r.uniform(0.5, 1.3); u = (x - cx + W / 2) % W - W / 2; q = np.clip(1 - np.abs(u) / (length / 2), 0, 1) ** 0.6; line = cy + 2.0 * np.sin(u / 150 + r.uniform(0, 6)) + 0.8 * np.sin(u / 31 + r.uniform(0, 6)) + dy * 0.4
        split = np.maximum(split, q * step(wide + 0.7, wide * 0.4, np.abs(y - line)) * (q > 0))
    return late, heart, halo, rings, split, fibre


def make(mid, seed, early, latec, knot, crack, note, rough, knots=4, cracks=3, ring=5.2, flat=34, tone=0.10, saw=0.6, depth=1.0, gray=0.0, **more):
    parts = [board(seed * 100 + i * 10, knots + (i % 3 == 0) - (i % 3 == 1), cracks, ring * (0.75, 1.25, 1, 0.85, 1.4, 1.1, 0.7)[i], flat * (0.5, 1.6, 1, 3.2, 0.8, 1.9, 1.2)[i]) for i in range(N)]
    late, heart, halo, rings, split, fibre = (np.concatenate([p[j] for p in parts], 0) for j in range(6)); shade = np.repeat(np.random.default_rng(seed).uniform(-1, 1, N), S)[:, None]; blotch = cloud((H, W), K, seed + 9, 0.9, 0.10, 1.4, 4)
    c = mix(np.broadcast_to(rgb(early), (H, W, 3)), rgb(latec), np.clip(late * 0.92 + 0.10 * halo, 0, 1)); L = lin(c) * np.exp(tone * (0.7 * shade + 0.45 * blotch) + 0.075 * fibre)[..., None]; c = srgb(L); c = mix(c, rgb(knot), 0.42 * halo); c = mix(c, mix(np.broadcast_to(rgb(knot), (H, W, 3)), rgb(crack), np.clip(0.30 - 0.25 * rings, 0, 1)), 0.90 * heart); c = mix(c, rgb(crack), 0.82 * split)
    if gray: c = mix(c, np.repeat(c.mean(2, keepdims=True), 3, 2) * rgb("#fffdf8"), np.clip(gray * (1 + 0.5 * blotch), 0, 1))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); marks = np.sin(x / K * 2 * np.pi * 150 + 1.2 * cloud((H, W), K, seed + 3, 0.5, 0.1)) * step(-0.3, 0.9, cloud((H, W), K, seed + 4, 0.6, 0.1))
    h = depth * (0.00010 * late + 0.00007 * fibre + 0.00005 * saw * marks - 0.0008 * split + 0.00012 * heart * rings)
    save(mid, c, relief(h, K, 0.6), np.clip(rough - 0.07 * late + 0.03 * blotch + 0.02 * fibre + 0.15 * split - 0.08 * heart, 0, 1), SIZE, note, "drawn by materials/lumber-treated-tan/make.py", "Original work", K, **more)


def plywood():
    """One sheet, 2.44 by 1.22 m, peeled from a log: wide wild flames, a few knots and football patches. Grain along u."""
    k = 839; h_, w_ = 1024, 2048; f = cloud((h_, w_), k, 71, 1.6, 0.26, 1.9, 4.5); g = cloud((h_, w_), k, 72, 0.40, 0.03, 1.1, 14) * 0.035; y, x = np.mgrid[0:h_, 0:w_].astype(np.float32); r = np.random.default_rng(73); heart = np.zeros((h_, w_), np.float32); halo = heart.copy(); patch = heart.copy(); edge = heart.copy()
    for i in range(11):
        cx, cy, s = r.uniform(0, w_), r.uniform(0, h_), r.uniform(6, 13); u, v = (x - cx + w_ / 2) % w_ - w_ / 2, (y - cy + h_ / 2) % h_ - h_ / 2; d = np.hypot(u / 1.25, v) / s; heart = np.maximum(heart, step(1.1, 0.8, d)); halo = np.maximum(halo, np.exp(-np.maximum(d - 1, 0) * 0.9)); f += 0.9 * np.exp(-(np.hypot(u / 2.2, v) / (s * 2.6)) ** 2)
    for i in range(3):
        cx, cy = r.uniform(200, w_ - 200), r.uniform(100, h_ - 100); u, v = x - cx, y - cy; d = np.maximum(np.abs(u) / 42 + (np.abs(v) / 24) ** 2, np.abs(v) / 24); patch = np.maximum(patch, step(1.02, 0.98, d)); edge = np.maximum(edge, np.exp(-((d - 1) / 0.03) ** 2))
    f = f * (1 - patch) + patch * (2 + y / 90); q = (f + g) * 4.2; t = q % 1; late = step(0.25, 0.8, t) * step(1.0, 0.93, t); fibre = cloud((h_, w_), k, 75, 0.12, 0.001, 0.4, 60); blotch = cloud((h_, w_), k, 76, 0.9, 0.12, 1.4, 3)
    c = mix(np.broadcast_to(rgb("#cfae82"), (h_, w_, 3)), rgb("#b1834f"), 0.80 * late); c = srgb(lin(c) * np.exp(0.07 * blotch + 0.06 * fibre)[..., None]); c = mix(c, rgb("#8a5a33"), 0.35 * halo); c = mix(c, rgb("#5d3a20"), 0.85 * heart); c = mix(c, rgb("#7d5a38"), 0.7 * edge)
    save("plywood-fir", c, relief(0.00008 * late + 0.00006 * fibre - 0.0002 * edge, k, 0.6), np.clip(0.72 + 0.03 * blotch - 0.05 * late, 0, 1), (w_ / k, h_ / k), "One sheet of sheathing plywood, grain along u", "drawn by materials/lumber-treated-tan/make.py", "Original work", k)


if __name__ == "__main__":
    only = sys.argv[1:]
    if not only or "tan" in only: make("lumber-treated-tan", 3, "#b9a07d", "#907052", "#5b3d26", "#3a281a", "Pressure-treated pine, clean and light brown, seven board faces along v, grain along u", 0.76, knots=3, cracks=2)
    if not only or "landscape" in only: make("timber-landscape-brown", 5, "#908069", "#6b5a47", "#47372a", "#2b2219", "Landscape timber, clean gray-brown, seven board faces along v, grain along u", 0.82, knots=3, cracks=4, ring=6.5, tone=0.12, saw=1.0, depth=1.5, gray=0.04)
    if not only or "spruce" in only: make("lumber-spruce", 8, "#d9bf93", "#bd9660", "#7b5030", "#5a3e26", "Bare framing lumber, spruce, seven board faces along v, grain along u", 0.68, knots=3, cracks=1, ring=3.6, flat=40, tone=0.08, saw=0.3, depth=0.7)
    if not only or "plywood" in only: plywood()
