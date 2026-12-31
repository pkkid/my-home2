"""Knotty pine for the basement: floor strips with staggered joints, and loose boards for paneling and trim. Cut from wood-pine-honey (Poly Haven coated_pine_02, CC0), recolored.
    uv run -q --with pillow --with numpy --with scipy materials/floor-plank-pine-knotty/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
M = pathlib.Path(__file__).resolve().parents[1]; SRC = M / "wood-pine-honey"; S = 2048; PX = S / 1.05
load = lambda n, m: np.asarray(Image.open(SRC / n).convert(m)).astype(float) / 255
C, N, R = load("color.jpg", "RGB"), load("normal.jpg", "RGB"), load("roughness.jpg", "L")
hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255


def dye(c, dark, mid, light, flat=0.6, knots=1.0):
    """Lightness picks the color. flat: how much of the difference between boards goes away."""
    L = c @ [.30, .59, .11]; base = gaussian_filter(L, (10, 200), mode="wrap"); L = L - base * flat + base.mean() * flat; lo, hi = np.percentile(L, [0.4, 99.5]); t = np.clip((L - lo) / (hi - lo), 0, 1)[..., None]
    m = np.median(t); d = t - m; t = np.clip(m + np.where(d < 0, d * np.clip(.42 + 1.5 * (-d - .12), .42, 1) * knots, d * .7), 0, 1)      # calm grain, dark knots
    return np.where(t < .62, hx(dark) + (hx(mid) - hx(dark)) * t / .62, hx(mid) + (hx(light) - hx(mid)) * (t - .62) / .38)


def save(mid, c, n, r, **spec):
    d = M / mid; d.mkdir(exist_ok=True); im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"))
    im(c).save(d / "color.jpg", quality=92, subsampling=0); im(n).save(d / "normal.jpg", quality=92, subsampling=0); im(r).save(d / "roughness.jpg", quality=90)
    (d / "material.json").write_text(json.dumps({"id": mid, "source": "https://polyhaven.com/a/coated_pine_02, recolored and cut into boards by materials/floor-plank-pine-knotty/make.py", "license": "CC0-1.0", **spec, "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n"); print(mid, (c.mean((0, 1)) * 255).round())


save("wood-pine-knotty-amber", dye(C, "4e2a1a", "b57a4e", "d09c6c", knots=.8), N, R, about="Varnished knotty pine, grain along u, boards about 0.1 m wide along v. Paneling and trim of the basement", size_m=[1.05, 1.05], roughness_range=[0.36, 0.58], normal_strength=0.45)
# ---- the floor: 24 strips of 0.0875 m in 2.1 m, joints staggered, thin dark gaps
F = dye(C, "4a2c18", "b98350", "d8ab74", .85, .5); Z = 2048; SIZE = 2.1; rows = 24; H = Z / rows; q = np.random.default_rng(4); out, on, orr = np.zeros((Z, Z, 3)), np.zeros((Z, Z, 3)), np.zeros((Z, Z)); band = 2048 / 10.65; step = PX * SIZE / Z
for k in range(rows):
    y0, y1 = round(k * H), round((k + 1) * H); cuts = np.sort((q.uniform() + np.arange(3) / 3 + q.uniform(-.06, .06, 3)) % 1) * Z; X = np.arange(Z); which = np.searchsorted(cuts, X) % 3
    for w in range(3):
        b = q.integers(0, 10); top = (0.45 + b) * band + 6; du = q.integers(0, S); s = 1 if q.random() < .5 else -1; tone = q.normal(0, .034); warm = q.normal(0, .012); xs = X[which == w]; start = cuts[w - 1] if w else cuts[2] - Z
        run = (xs - start) % Z
        sx = ((du + s * run * step) % S).astype(int); sy = ((top + (np.arange(y1 - y0) + .5) * step * 1.02) % S).astype(int); g = np.ix_(sy, sx); c = F[g] * (1 + tone) * np.array([1 + warm, 1, 1 - warm]); nn = N[g].copy()
        if s < 0: nn[..., 0] = 1 - nn[..., 0]
        out[np.ix_(range(y0, y1), xs)] = c; on[np.ix_(range(y0, y1), xs)] = nn; orr[np.ix_(range(y0, y1), xs)] = R[g]
    out[y0] *= .55; out[y1 - 1] *= .82; on[y0, :] = (.5, .30, .9)
    for c in cuts: out[y0:y1, int(c) % Z] *= .6
save("floor-plank-pine-knotty", out, on, orr, about="Floor of knotty pine strips, 0.0875 m wide, along u", size_m=[SIZE, SIZE], roughness_range=[0.30, 0.50], normal_strength=0.4)
