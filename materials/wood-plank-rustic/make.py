"""Makes the wood materials of the living room furniture from CC0 scans by Poly Haven.

    uv run -q --with pillow --with numpy --with scipy materials/wood-plank-rustic/make.py [material ...]

The plank textures hold one board per row, each with its own grain and tone, and end grain in the last row. Grain runs along u.
`assets/kit/boards.py` knows the rows. Downloads are kept in build/polyhaven/ (never committed).
"""
import json, pathlib, sys, urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT = pathlib.Path(__file__).resolve().parents[2]; CACHE = ROOT / "build/polyhaven"; CACHE.mkdir(parents=True, exist_ok=True)
Image.MAX_IMAGE_PIXELS = None
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)
back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
LUM = np.array([0.2126, 0.7152, 0.0722])


def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=180).read()


def source(pid, kind, res, size):
    p = CACHE / f"{pid}-{kind}-{res}.jpg"; small = CACHE / f"{pid}-{kind}-{res}-{size}.npy"
    if small.exists(): return np.load(small).astype(np.float64) / 255
    if not p.exists(): p.write_bytes(get(json.loads(get(f"https://api.polyhaven.com/files/{pid}"))[kind][res]["jpg"]["url"]))
    im = Image.open(p).convert("RGB")
    if im.size[0] != size: im = im.resize((size, size), Image.LANCZOS)
    np.save(small, np.asarray(im)); return np.asarray(im, np.float64) / 255


def save(mid, spec, color=None, normal=None, rough=None):
    out = ROOT / "materials" / mid; out.mkdir(exist_ok=True); files = {}
    if color is not None: Image.fromarray((np.clip(back(color), 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "color.jpg", quality=93); files["color"] = "color.jpg"
    if normal is not None:
        n = normal * 2 - 1; n /= np.linalg.norm(n, axis=2, keepdims=True); Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)).save(out / "normal.jpg", quality=93); files["normal"] = "normal.jpg"
    if rough is not None: Image.fromarray((np.clip(rough, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "roughness.jpg", quality=92); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, **spec, "license": "CC0-1.0", "files": files}, indent=2) + "\n"); print(mid, "saved")


AUTHORS = ["Charlotte Baglioni", "Amal Kumar"]


def wrapblur(a, s, axis=None):
    s = s if isinstance(s, tuple) else (s, s); return nd.gaussian_filter(a, (*s, 0) if a.ndim == 3 else s, mode="wrap")


def height_normal(h, strength):                                # h in pixels, OpenGL style
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * strength; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * strength
    n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def endgrain(h, w, seed):
    """Growth rings cut across: flat arcs around a heart below the board, uneven ring widths, fine pores, a few drying cracks."""
    r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(float); boards = []
    out = np.zeros((h, w)); n = 6; seg = w // n
    for k in range(n):
        cx, cy = (k + 0.5) * seg + r.uniform(-0.3, 0.3) * seg, h * r.uniform(1.1, 1.7) * (1 if k % 2 else -0.6)
        wob = nd.gaussian_filter(r.normal(size=(h, w)), 22, mode="wrap") * 90
        d = np.hypot(x - cx, (y - cy) * 1.05) + wob; ring = np.cumsum(0.6 + r.random(4000) * 0.9) * 5.5; i = np.searchsorted(ring, d); lo = np.where(i > 0, ring[np.maximum(i - 1, 0)], 0); f = (d - lo) / (ring[i] - lo)
        m = (x >= k * seg) & (x < (k + 1) * seg + (n * seg < w) * (k == n - 1) * w); out = np.where(m, f ** 2.2, out)
    return nd.gaussian_filter(out, 0.7) + nd.gaussian_filter(r.normal(size=(h, w)), 0.8) * 0.22


def planks(size, rows, metres, take, tones, dye, keep, contrast, mid, spec, rough, floor=0.42, end=1.3):
    """take: for each row (y0, y1 in parts of 1100, mirror, shift, metres shown) of the source floor; the last row becomes end grain."""
    S = 2048; scan = {k: (to(source(k, "Diffuse", a, S)), source(k, "nor_gl", "2k", S), source(k, "Rough", "2k", S)[..., 0]) for k, a in (("raw_wooden_floor_01", "4k"), ("wood_planks", "2k"))}
    H = size // rows; W = size; C, N, R = np.zeros((size, W, 3)), np.zeros((size, W, 3)), np.zeros((size, W)); N[...] = (0.5, 0.5, 1)
    for r, (y0, y1, mirror, shift, crop) in enumerate(take):
        smooth = y0 < 0; c, n, ro = scan["wood_planks" if smooth else "raw_wooden_floor_01"]; y0, y1 = abs(y0), abs(y1)      # the smoother boards come from a second scan, stretched by a third along the grain
        a, b = round(y0 / 1100 * S), round(y1 / 1100 * S); idx = np.arange(a, b) % S
        bc, bn, br = c[idx].copy(), n[idx].copy(), ro[idx].copy()
        lum = bc @ LUM; sat = (bc.max(2) - bc.min(2)) / (bc.max(2) + 1e-6)
        paint = nd.gaussian_filter(((lum > 0.34) & (sat < 0.5) & (not smooth)).astype(float), 2.0) > 0.25      # old white paint
        if smooth: paint[:, :26] = paint[:, -26:] = True      # the joint at the edge of that scan
        paint = nd.binary_dilation(paint, iterations=7); near = wrap1(bc, paint, 70)
        for step in (260, -310, 520, -640, 810, 1100):          # cover it with wood from further along the same board
            ok = paint & ~np.roll(paint, step, 1)
            if not ok.any(): continue
            src = np.roll(bc, step, 1) * np.clip(near / np.maximum(np.roll(near, step, 1), 1e-3), 0.6, 1.6); m = nd.gaussian_filter(ok.astype(float), 2.5)[..., None]; m = np.where(ok[..., None], np.maximum(m, 0.85), m * 0.9)
            bc = bc * (1 - m) + src * m; bn = bn * (1 - m) + np.roll(bn, step, 1) * m; br = br * (1 - m[..., 0]) + np.roll(br, step, 1) * m[..., 0]; paint = paint & ~ok
        slow = nd.gaussian_filter(bc @ LUM, (12, 120), mode=("nearest", "wrap")); bc *= ((slow.mean() / slow) ** 0.75)[..., None]      # even out dirt and wear
        g = bc @ LUM; mean = bc.mean((0, 1)); own = bc / mean; gray = (g / g.mean())[..., None]
        k = keep * (0.6 if smooth else 1); v = (own * k + gray * (1 - k)); v = np.clip(v, 0.03, None) ** contrast; v = np.minimum(v, 1.7 + (v - 1.7) * 0.2); v = np.where(v < floor, floor * (0.55 + 0.45 * v / floor), v); v += 0.3 * (v - nd.gaussian_filter(v, (1.2, 1.2, 0), mode=("nearest", "wrap", "nearest"))); v = np.maximum(v, 0.08); v /= v.mean((0, 1))
        dark = np.clip(1 - v.mean(2, keepdims=True), 0, 1); v = v * (1 - dark * np.array([0.0, 0.16, 0.26])); v /= v.mean((0, 1))
        if smooth: v = np.clip(v, 0.02, None) ** 1.5; v /= v.mean((0, 1))
        if mirror: v, bn, br = v[:, ::-1], bn[:, ::-1] * [-1, 1, 1] + [1, 0, 0], br[:, ::-1]
        v, bn, br = (np.roll(q, shift, 1) for q in (v, bn, br)); L = round(crop / 2.0 * S)
        def fit(q, clip=True):
            q = q[:, :L] if L < S else q
            if L < S:                                          # blend the ends so that the row still repeats
                k = 90; ramp = np.linspace(0, 1, k)[None, :, None] if q.ndim == 3 else np.linspace(0, 1, k)[None]; q = q.copy()
            z = (H / q.shape[0], W / q.shape[1]) + ((1,) if q.ndim == 3 else ()); o = nd.zoom(q, z, order=1); return o[:H, :W]
        C[r * H:(r + 1) * H] = fit(v) * rgb(dye) * tones[r]; N[r * H:(r + 1) * H] = fit(bn); R[r * H:(r + 1) * H] = fit(br)
    e = endgrain(H, W, 3); e = (e - e.mean()) / e.std(); r = rows - 1
    C[r * H:] = (np.clip(1.12 - 0.2 * e, 0.3, 1.7)[..., None] * rgb(dye) * end)[: size - r * H] if size - r * H <= H else np.concatenate([np.clip(1.12 - 0.2 * e, 0.3, 1.7)[..., None] * rgb(dye) * end] * 2)[: size - r * H]
    N[r * H:r * H + H] = height_normal(-e, 0.12); R[r * H:] = R[:r * H].mean() + 0.1
    save(mid, {"source": "https://polyhaven.com/a/raw_wooden_floor_01 and https://polyhaven.com/a/wood_planks, boards sorted into rows, cleaned, and dyed by make.py; end grain drawn by code", "authors": AUTHORS, "size_m": metres, "roughness_range": rough, "dyed": dye}, C, N, R)


def wrap1(a, mask, s):                                          # slow color changes along the board, ignoring painted places
    w = (~mask).astype(float); f = lambda q: nd.gaussian_filter(q, (6, s), mode=("nearest", "wrap"))
    return np.stack([f(a[..., i] * w) / np.maximum(f(w), 1e-3) for i in range(3)], -1)


def blendcrop(a, k):
    """Cuts a k by k piece that still repeats, by fading its first tenth into what follows the last."""
    b = k // 10
    if k + b > a.shape[0]: return a
    o = a[:k, :k + b].copy(); t = np.linspace(0, 1, b)[None, :, None]; o[:, :b] = o[:, :b] * t + a[:k, k:k + b] * (1 - t); o = o[:, :k]
    t = np.linspace(0, 1, b)[:, None, None]; q = a[k:k + b, :k + b].copy(); u = np.linspace(0, 1, b)[None, :, None]; q[:, :b] = q[:, :b] * u + a[k:k + b, k:k + b] * (1 - u); o[:b] = o[:b] * t + q[:, :k] * (1 - t); return o


def veneer(mid, pid, dye, keep, contrast, size, metres, turn, rough, crop=1.0, strength=1.0, tone=1.0):
    c = to(source(pid, "Diffuse", "2k", 2048)); n = source(pid, "nor_gl", "2k", 2048); r = source(pid, "Rough", "2k", 2048)
    if turn: c, r = np.rot90(c), np.rot90(r); n = np.rot90(n); n = np.stack([1 - n[..., 1], n[..., 0], n[..., 2]], -1)
    k = round(crop * 2048); c, n, r = (blendcrop(q, k) for q in (c, n, r))
    v = c / c.mean((0, 1)); g = (c @ LUM); g = (g / g.mean())[..., None]; v = np.clip(v * keep + g * (1 - keep), 0.02, None) ** contrast; v /= v.mean((0, 1))
    f = lambda q: np.asarray(Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS), np.float64) / 255
    save(mid, {"source": f"https://polyhaven.com/a/{pid}", "size_m": metres, "roughness_range": rough, "normal_strength": strength, "dyed": dye}, to(f(back(v * rgb(dye)))), f(n), f(r)[..., 0])


FLOOR = {"knots": (50, 137), "cathedral": (142, 227), "stripe": (785, 871), "calm": (876, 961), "arrows": (967, 1054), "edge": (1059, 1145), "worn": (694, 781), "dark": (602, 688),
         "smooth-a": (-154, -273), "smooth-b": (-280, -403), "smooth-c": (-882, -986), "smooth-d": (-413, -513), "smooth-e": (-526, -629)}
def row(k, mirror=False, shift=0, crop=2.0): return (*FLOOR[k], mirror, shift, crop)

def powder():
    r = np.random.default_rng(4); n = 512; big = wrapblur(r.normal(size=(n, n)), 40); big /= big.std(); fine = wrapblur(r.normal(size=(n, n)), 1.6); fine /= fine.std()
    save("metal-black-powder", {"source": "made for this project (make.py)", "color": "#171717", "metallic": 0.0, "size_m": [0.25, 0.25], "normal_strength": 1.0}, None, height_normal(fine, 0.035), 0.40 + 0.012 * big + 0.02 * fine)


def plastic(mid, color, rough):                                 # fine molded grain
    r = np.random.default_rng(6); n = 256; fine = wrapblur(r.normal(size=(n, n)), 1.3); fine /= fine.std(); big = wrapblur(r.normal(size=(n, n)), 25); big /= big.std()
    save(mid, {"source": "made for this project (make.py)", "color": color, "size_m": [0.08, 0.08], "normal_strength": 0.7}, None, height_normal(fine, 0.03), rough + 0.007 * big + 0.02 * fine)


def pine():
    """Knotty pine under a dark walnut stain, for the side table: boards of one scan, one per row, and end grain in the last row."""
    S, rows, dye = 2048, 10, "#6f4a31"; pid = "coated_pine_02"; c = to(source(pid, "Diffuse", "2k", S)); n = source(pid, "nor_gl", "2k", S); r = source(pid, "Rough", "2k", S)[..., 0]; g = c @ LUM; H = S // rows
    C, N, R = np.zeros((S, S, 3)), np.zeros((S, S, 3)), np.zeros((S, S)); cut = [(104, 262), (272, 460), (660, 842), (850, 1032), (1042, 1224), (1246, 1418), (1428, 1608), (1042, 1224), (850, 1032)]; tones = [1, .94, 1.05, 1.02, .97, 1.06, .93, 1.0, .98]
    for i, ((a, b), t) in enumerate(zip(cut, tones)):
        flip = i > 6; q = g[a:b]; slow = nd.gaussian_filter(q, (30, 160), mode=("nearest", "wrap")); v = q * (slow.mean() / slow) ** 0.7; v = v / np.median(v); v = np.clip(v, 0.12, None) ** 1.25; v += 0.6 * (v - nd.gaussian_filter(v, 2.0, mode=("nearest", "wrap"))); v = np.clip(v, 0.16, 1.9)
        z = lambda x: nd.zoom(x, (H / (b - a),) + (1,) * (x.ndim - 1), order=1)[:H]; v, m, ro = z(v), z(n[a:b]), z(r[a:b])
        if flip: v, m, ro = np.roll(v[:, ::-1], 700, 1), np.roll(m[:, ::-1] * [-1, 1, 1] + [1, 0, 0], 700, 1), np.roll(ro[:, ::-1], 700, 1)
        warm = np.clip(v, 0, 1.6)[..., None] ** np.array([0.92, 1.05, 1.12]); C[i * H:i * H + len(v)] = warm * rgb(dye) * t; N[i * H:i * H + len(v)] = m; R[i * H:i * H + len(v)] = ro      # the stain is redder where it is thin, darker in the knots
    k = 9 * H; e = endgrain(S - k, S, 5); e = (e - e.mean()) / e.std(); C[k:] = np.clip(1.0 - 0.24 * e, 0.3, 1.7)[..., None] * rgb(dye) * 0.95; N[k:] = height_normal(-e, 0.10); R[k:] = r.mean() + 0.05
    save("wood-pine-walnut", {"source": f"https://polyhaven.com/a/{pid}, dyed by make.py; end grain drawn by code", "size_m": [1.05, 1.05], "roughness_range": [0.36, 0.62], "normal_strength": 0.6, "dyed": dye}, C, N, R)


MAKE = {
    "wood-pine-walnut": pine,
    "metal-black-powder": powder,
    "wood-plank-rustic": lambda: planks(2048, 12, [2.0, 2.0],
        [row("arrows"), row("knots"), row("cathedral"), row("calm", False, 700), row("stripe"), row("smooth-a"), row("smooth-b", True, 300), row("arrows", True, 900), row("smooth-c", False, 500), row("cathedral", True, 1200), row("smooth-e", True, 500)],
        [0.94, 0.88, 1.16, 0.84, 1.2, 0.92, 1.04, 1.12, 0.78, 0.88, 1.0], "#775339", 0.8, 0.78, "wood-plank-rustic", {}, [0.34, 0.74], 0.52, 1.35),
    "plastic-black-matte": lambda: plastic("plastic-black-matte", "#131314", 0.46),
    "plastic-orange-red": lambda: plastic("plastic-orange-red", "#c23a17", 0.38),
    "wood-plank-light": lambda: planks(1024, 6, [1.0, 1.0], [row("cathedral", True, 300, 1.0), row("stripe", False, 100, 1.0), row("arrows", False, 500, 1.0), row("calm", True, 0, 1.0), row("edge", True, 700, 1.0)],
        [1.0, 1.1, 0.95, 0.9, 1.04], "#a07b61", 0.4, 0.72, "wood-plank-light", {}, [0.4, 0.75]),
    "wood-espresso": lambda: veneer("wood-espresso", "wood_table_001", "#331711", 0.3, 0.5, 1024, [0.75, 0.75], True, [0.2, 0.5], 0.5, 0.35),
    "wood-maple": lambda: veneer("wood-maple", "white_maple_veneer", "#b8946a", 0.6, 1.5, 512, [0.4, 0.4], False, [0.4, 0.6], 0.4, 0.4),
    "wood-walnut-warm": lambda: veneer("wood-walnut-warm", "walnut_veneer_02", "#875b3c", 0.5, 1.1, 1024, [1.0, 1.0], False, [0.38, 0.58], 1.0, 0.4),
    "wood-boxwood": lambda: veneer("wood-boxwood", "cherry_veneer", "#bd8c4e", 0.5, 1.6, 512, [0.3, 0.3], False, [0.2, 0.45], 0.3, 0.35),
    "wood-ebony": lambda: veneer("wood-ebony", "white_maple_veneer", "#15110f", 0.3, 2.0, 512, [0.4, 0.4], False, [0.16, 0.42], 0.4, 0.35),
}
if __name__ == "__main__":
    for k in sys.argv[1:] or MAKE: MAKE[k]()
