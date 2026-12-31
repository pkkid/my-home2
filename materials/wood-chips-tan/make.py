"""Loose wood chips, laid down piece by piece like real ones: `wood-chips-tan` (play area). Also the outside of
the shed: `siding-lavender-gray`, `vinyl-trim-white`, `shingle-charcoal-shed`, `concrete-block-gray`, and field stones `stone-field-gray`.
Run: uv run -q --with numpy --with scipy --with opencv-python-headless materials/wood-chips-tan/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
BY = "drawn by materials/wood-chips-tan/make.py"


def heap(n, k, count, size, shape, paint, seed, lift, floor):
    """Drops flat pieces on a square that wraps. Each lies on what is under it, a little tilted. shape(rng, u, v, a, b) says how far inside a piece a point is,
    paint(rng) gives its color and grain. Returns height, color, and a number for every piece."""
    r = np.random.default_rng(seed); h = np.zeros((n, n), np.float32); c = np.broadcast_to(lin(rgb(floor)), (n, n, 3)).copy(); grain = cloud((n, n), k, seed + 1, 0.05, 0.0009, 0.4, 14)
    for i in range(count):
        a, b, thick = size(r); cx, cy, t = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 6.283); m = int(max(a, b) * k * 0.75) + 2; ys, xs = np.arange(int(cy) - m, int(cy) + m + 1), np.arange(int(cx) - m, int(cx) + m + 1); X, Y = np.meshgrid(xs - cx, ys - cy)
        u, v = (X * np.cos(t) + Y * np.sin(t)) / k, (-X * np.sin(t) + Y * np.cos(t)) / k; d = shape(r, u, v, a, b); on = d > 0
        if not on.any(): continue
        ix = np.ix_(ys % n, xs % n); under = h[ix]; rest = float(np.quantile(under[on], 0.72)); tx, ty = r.normal(0, lift, 2); top = rest + thick * np.clip(d / (0.18 * min(a, b)), 0, 1) ** 0.6 * (0.75 + 0.25 * np.clip(d / (0.5 * min(a, b)), 0, 1)) + u * tx + v * ty; win = on & (top > under)
        col, g = paint(r); gy, gx = r.integers(0, n, 2); q = grain[(ys[:, None] + gy) % n, (xs[None] + gx) % n] if g == 0 else at(grain, (v * k + gy).astype(np.float32), (u * k + gx).astype(np.float32)); C = c[ix]; C[win] = (col * np.exp(0.14 * q)[..., None])[win]; c[ix] = C; H = under.copy(); H[win] = top[win]; h[ix] = H
    return h, c


def chips():
    n, k = 2048, 2048 / 1.4
    def size(r): a = r.uniform(0.010, 0.046) * r.uniform(0.7, 1); return a, a * r.uniform(0.18, 0.55), r.uniform(0.0015, 0.0045)
    def shape(r, u, v, a, b):
        s1, s2, w = r.normal(0, 0.45), r.normal(0, 0.45), r.uniform(-0.25, 0.25); e = b * 0.10 * np.sin(u / a * r.uniform(8, 18) + r.uniform(0, 6)); return np.minimum(a / 2 - np.abs(u + v * (s1 if r.random() < .5 else s2)), b / 2 * (1 + w * u / a * 2) - np.abs(v + e * 0.6))
    tones = [lin(rgb(x)) for x in ("#d3b081", "#c79d69", "#b98a57", "#dcbf95", "#a87848", "#c9a878", "#94673f", "#e0c8a2")]
    def paint(r): c = tones[r.choice(8, p=[.18, .19, .16, .14, .11, .12, .05, .05])] * r.uniform(0.80, 1.12); return c, 1
    h, c = heap(n, k, 40000, size, shape, paint, 4, 0.22, "#6b4d30"); deep = np.clip((ndimage.gaussian_filter(h, 9, mode="wrap") - h) / 0.0045, 0, 1); c = c * (1 - 0.50 * deep)[..., None]
    save("wood-chips-tan", srgb(c), relief(h * 0.75, k, 0.7), np.clip(0.80 + 0.04 * cloud((n, n), k, 9, 0.2, 0.003), 0, 1), (1.4, 1.4), "Clean tan wood chips, up to 4 cm long", BY, "Original work", round(k))


def siding():
    k = 1000; H, W = 512, 2048; g = cloud((H, W), k, 31, 0.25, 0.0016, 0.7, 30); wave = np.sin((np.mgrid[0:H, 0:W][0] + 5 * cloud((H, W), k, 32, 0.7, 0.05, 1.6, 6)) / H * 2 * np.pi * 88 + 1.6 * g); emboss = 0.5 * g + 0.5 * wave * step(-0.2, 0.8, cloud((H, W), k, 33, 0.5, 0.06, 1, 6)); tone = cloud((H, W), k, 34, 1.0, 0.15, 1.5, 4)
    L = lin(np.broadcast_to(rgb("#b4b0bb"), (H, W, 3))) * np.exp(0.012 * tone + 0.010 * emboss)[..., None]; save("siding-lavender-gray", srgb(L), relief(0.000045 * emboss, k, 0.8), np.clip(0.50 + 0.02 * tone + 0.015 * emboss, 0, 1), (W / k, H / k), "Vinyl siding, light lavender gray, faint embossed grain along u", BY, "Original work", k)
    tone = cloud((512, 512), 1000, 41, 0.4, 0.04); f = cloud((512, 512), 1000, 42, 0.02, 0.002); L = lin(np.broadcast_to(rgb("#e7e7e4"), (512, 512, 3))) * np.exp(0.008 * tone)[..., None]; save("vinyl-trim-white", srgb(L), relief(0.000012 * f, 1000, 0.8), np.clip(0.42 + 0.02 * tone + 0.02 * f, 0, 1), (0.512, 0.512), "White vinyl and painted trim outdoors", BY, "Original work", 1000)


def shingles():
    """Six bands of mineral granules along v, 0.17 m each, from light to dark. A tab takes its picture from one band (assets/yard-kit)."""
    k = 1000; n = 1020; m = 1024; r = np.random.default_rng(51); size = 0.0017 * k; pts = r.uniform(0, 1, (int(n * m / size ** 2 * 1.3), 2)) * (n, m); tile = np.concatenate([pts + (a, b) for a in (-n, 0, n) for b in (-m, 0, m)]); keep = ((tile > -8) & (tile < (n + 8, m + 8))).all(1); idx = np.tile(np.arange(len(pts)), 9)[keep]; from scipy.spatial import cKDTree
    yy, xx = np.mgrid[0:n, 0:m]; d, near = cKDTree(tile[keep]).query(np.stack([yy, xx], -1).reshape(-1, 2), k=2); near = idx[near[:, 0]].reshape(n, m); gap = (d[:, 1] - d[:, 0]).reshape(n, m)
    band = np.minimum((yy * 6 // n), 5); base = [lin(rgb(x)) for x in ("#6c6e74", "#5d5f65", "#505258", "#46484d", "#3b3d42", "#323439")]; val = r.standard_normal(len(pts))[near]; warm = r.standard_normal(len(pts))[near]; blot = cloud((n, m), k, 52, 0.25, 0.02, 1.2)
    c = np.stack(base)[band] * np.exp(0.30 * val + 0.06 * blot)[..., None]; c *= 1 + np.clip(warm * 0.05, -.1, .1)[..., None] * np.array([1, 0.2, -1]); c *= (0.55 + 0.45 * step(0.1, 1.1, gap))[..., None]; h = step(0, 1.4, gap) * (0.6 + 0.25 * val) * 0.0006 + 0.00010 * blot
    save("shingle-charcoal-shed", srgb(c), relief(h, k, 0.5), np.clip(0.90 + 0.03 * val, 0, 1), (m / k, n / k), "Mineral granules in six shades of charcoal, bands of 0.17 m along v", BY, "Original work", k)


def stones():
    n, k = 512, 1280; a, b, p = cloud((n, n), k, 61, 0.10, 0.008, 1.1), cloud((n, n), k, 62, 0.02, 0.0012, 0.4), cloud((n, n), k, 63, 0.02, 0.002, 0.5); pit = step(1.5, 2.4, p); c = ramp(0.55 * a + 0.5 * b, [(-2, "#83827d"), (0, "#9b9a94"), (2, "#b2b1aa")], True); c = mix(c, rgb("#5f5e5a"), pit * 0.7); save("concrete-block-gray", c, relief(0.00022 * b - 0.0009 * pit, k, 0.7), np.clip(0.88 + 0.03 * a, 0, 1), (0.4, 0.4), "Cast concrete block, open pores", BY, "Original work", k)
    n, k = 1024, 1280; a, b, s = cloud((n, n), k, 71, 0.35, 0.02, 1.2), cloud((n, n), k, 72, 0.02, 0.0012, 0.4), cloud((n, n), k, 73, 0.006, 0.0014, 0.1); c = ramp(0.5 * a + 0.45 * b, [(-2, "#827e76"), (-0.6, "#8d8981"), (0.5, "#99958c"), (2, "#a7a298")], True); w = cloud((n, n), k, 74, 0.9, 0.25, 1.6); c = mix(c, rgb("#8d7a61"), 0.55 * step(0.3, 1.5, w)); c = mix(c, rgb("#747b84"), 0.55 * step(0.3, 1.5, -w)); c = mix(c, rgb("#54524f"), 0.5 * step(1.4, 2.2, s)); c = mix(c, rgb("#c3beb2"), 0.4 * step(1.6, 2.4, -s)); save("stone-field-gray", c, relief(0.00030 * b + 0.0010 * a, k, 0.7), np.clip(0.80 + 0.04 * b, 0, 1), (0.8, 0.8), "Clean field stone, granite with dark and light grains", BY, "Original work", k)


if __name__ == "__main__":
    for f in (chips, siding, shingles, stones):
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f()
