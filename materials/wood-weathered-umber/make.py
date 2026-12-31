"""Old barn wood, stained dark brown: long cracks along the grain, a few knots, and pale streaks where the stain has worn off. Four boards stacked along v, each 0.040 m wide, grain along u.
Run: uv run -q --with numpy --with scipy --with opencv-python-headless materials/wood-weathered-umber/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

K = 2400; H, W, N = 384, 576, 4; S = H // N; SIZE = (W / K, H / K); L, C, R, G = [], [], [], []
y, x = np.mgrid[0:S, 0:W].astype(np.float32)
for i in range(N):
    r = np.random.default_rng(40 + i); wave = cloud((S, W), K, 50 + i, .12, .02, 1.6, 7) * 7; v = y + wave; d = np.full((S, W), 9., np.float32)
    for _ in range(2 if i % 2 else 1):
        cx, cy, s = r.uniform(.15, .85) * W, r.uniform(.25, .75) * S, r.uniform(5, 8); u, q = x - cx, y - cy; v = v + np.sign(q) * s * 1.5 * np.exp(-(u / (s * 4)) ** 2 - np.abs(q) / (s * 2)); d = np.minimum(d, np.hypot(u / 1.4, q) / s)
    grain = .5 + .5 * np.sin(v * 2 * np.pi / r.uniform(6.5, 9) + 1.3 * cloud((S, W), K, 60 + i, .06, .008, 1, 8)); fibre = cloud((S, W), K, 70 + i, .05, .0008, .5, 40); crack = np.zeros((S, W), np.float32)
    for _ in range(26):
        cx, cy, n, w = r.uniform(0, W), r.uniform(2, S - 2), r.uniform(40, 240), r.uniform(.4, 1.5); q = np.clip(1 - np.abs(x - cx) / (n / 2), 0, 1) ** .6; line = cy - (wave - wave[int(cy), int(cx)]) + 1.2 * np.sin(x / 31 + cx); crack = np.maximum(crack, step(w + .8, w * .3, np.abs(y - line)) * step(0, .3, q))
    worn = step(1.02, 1.42, cloud((S, W), K, 80 + i, .06, .006, 1.1, 3) * .75 + .75 * fibre * .6 + .55 * cloud((S, W), K, 85 + i, .012, .0012, .7, 9)) * step(.25, .6, grain) * (1 - crack); L.append(grain); C.append(crack); R.append(worn); G.append(np.stack([fibre, step(1.1, .7, d)]))
grain, crack, worn = (np.concatenate(q) for q in (L, C, R)); fibre, knot = np.concatenate(G, 1); blotch = cloud((H, W), K, 99, .1, .01, 1.4, 3)
c = mix(np.broadcast_to(rgb("#46362f"), (H, W, 3)), rgb("#2c2120"), np.clip(.75 * grain, 0, 1)); c = srgb(lin(c) * np.exp(.16 * blotch + .13 * fibre)[..., None]); c = mix(c, rgb("#a98d83"), .72 * worn); c = mix(c, rgb("#1b1413"), .6 * knot); c = mix(c, rgb("#0d0908"), .85 * crack)
save("wood-weathered-umber", c, relief(-.0011 * crack - .00022 * grain + .00005 * fibre - .0001 * worn, K, .6), .74 + .08 * worn + .05 * blotch, SIZE, "Dark stained old barn wood with cracks and worn streaks, four boards along v, grain along u", texels=K)
