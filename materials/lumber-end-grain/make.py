"""Sawn ends of softwood boards (four different ones, 0.16 m each), and the molded plastics and powder coat of the swing set.
Run: uv run -q --with numpy --with scipy --with opencv-python-headless materials/lumber-end-grain/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
BY = "drawn by materials/lumber-end-grain/make.py"


def ends():
    k = 1600; n = 256; C, h = np.zeros((2 * n, 2 * n, 3), np.float32), np.zeros((2 * n, 2 * n), np.float32); y, x = np.mgrid[0:n, 0:n].astype(np.float32) - n / 2
    for i, (cx, cy) in enumerate(((20, -170), (-210, 60), (14, 30), (150, 210))):
        r = np.random.default_rng(i); w = cloud((n, n), k, i + 3, 0.06, 0.02) * 3; an = np.arctan2(y - cy, x - cx); rad = np.hypot(x - cx, y - cy) + w; t = np.interp(rad, np.linspace(0, 500, 90), np.cumsum(np.maximum(0.4, 1 + 0.4 * r.standard_normal(90))) * 500 / 90) / 9.5 % 1; late = step(0.3, 0.85, t) * step(1.0, 0.93, t); fine = cloud((n, n), k, i + 9, 0.02, 0.0007, 0.3)
        ray = step(0.93, 1.0, np.sin(an * (26 + 3 * i) + 0.4 * w)) * step(30, 60, rad); crack = sum(step(0.020, 0.004, np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) * np.maximum(rad, 1) / 60) * step(q, q * 0.6, rad) for a, q in zip(r.uniform(-3, 3, 3), r.uniform(60, 220, 3)))
        c = mix(np.broadcast_to(rgb("#a98b63"), (n, n, 3)), rgb("#7d5d3c"), 0.75 * late); c = srgb(lin(c) * np.exp(0.13 * fine)[..., None]); c = mix(c, rgb("#8b6c48"), 0.3 * ray); c = mix(c, rgb("#3b2a1b"), 0.8 * np.clip(crack, 0, 1)); q = (slice(i // 2 * n, i // 2 * n + n), slice(i % 2 * n, i % 2 * n + n)); C[q] = c; h[q] = 0.00006 * late + 0.00008 * fine - 0.0006 * np.clip(crack, 0, 1)
    save("lumber-end-grain", C, relief(h, k, 0.6), np.full((2 * n, 2 * n), 0.88, np.float32), (0.32, 0.32), "Sawn ends of pine boards, four different ones", BY, "Original work", k)


def plastic(mid, color, rough, note, bumps=0.00001, grain=0.0012, size=512, k=2000, spread=0.03, **more):
    t, f = cloud((size, size), k, 5, 0.2, 0.02), cloud((size, size), k, 6, 0.01, grain, 0.3); L = lin(np.broadcast_to(rgb(color), (size, size, 3))) * np.exp(0.02 * t)[..., None]; save(mid, srgb(L), relief(bumps * f, k, 0.6), np.clip(rough + spread * 0.6 * t + spread * 0.5 * f, 0, 1), (size / k, size / k), note, BY, "Original work", k, **more)


if __name__ == "__main__":
    ends(); plastic("plastic-blue-royal", "#21488f", 0.40, "Blow-molded royal blue plastic, fine pebble"); plastic("paint-bracket-blue", "#2783b8", 0.36, "Bright blue powder coat on steel", 0.000006)
    plastic("plastic-sun-yellow", "#e3c12c", 0.30, "Molded yellow grip"); plastic("plastic-coral-red", "#cf4a3c", 0.38, "Molded coral red grip"); plastic("plastic-sky-blue", "#2a9ad0", 0.38, "Molded sky blue grip"); plastic("rubber-belt-navy", "#1f2f55", 0.62, "Navy rubber belt of a swing", 0.00002, 0.0008)
