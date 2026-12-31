"""Paints the skin of one person: color, and a surface picture with bumps and shine.

Everything is painted in 3D, on one plain reference body, so that cheeks, lips, and knuckles land in the right place
whatever shape the person has. No photographs are used.
"""
import cv2, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from human import Human

PLAIN = {"macro": {"gender": 0.5, "age": 0.5}, "height_m": 1.7}


def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0


def noise(p, size, seed, octaves=3):
    """Soft random values between about -1 and 1. size: how large its spots are, in meters."""
    out, r = np.zeros(len(p)), np.random.default_rng(seed)
    for o in range(octaves):
        grid = r.normal(size=(48, 48, 48)); q = (p / size * 2 ** o + r.uniform(0, 48, 3)).T
        out += ndimage.map_coordinates(ndimage.spline_filter(grid, 2, mode="grid-wrap"), q, order=2, mode="grid-wrap", prefilter=False) * 0.55 ** o
    return out / 1.3


def raster(uv, tris, values, size):
    """Spreads values from the corners of triangles over a picture. Returns them, and which texels are covered."""
    out = np.zeros((size, size, values.shape[-1]), np.float32); hit = np.zeros((size, size), bool); P = uv * size
    P = np.stack([P[..., 0], size - P[..., 1]], -1) - 0.5
    for t in tris:
        a, b, c = P[t[0]], P[t[1]], P[t[2]]; lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int); lo = np.maximum(lo, 0); hi = np.minimum(hi, size - 1)
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9 or (hi < lo).any(): continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det; v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det
        e = -0.02; ok = (u >= e) & (v >= e) & (u + v <= 1 - e)
        if not ok.any(): continue
        w = np.stack([1 - u - v, u, v], -1)[ok]; out[y[ok], x[ok]] = w @ values[t]; hit[y[ok], x[ok]] = True
    return out, hit


def paint(spec, atlas, brow, size=2048):
    """atlas: dict of uv (n, 2), tris, plain (n, 3: the same points on the plain body), part (n: 0 head, 1 hand, 2 arm or other), nail (n), mm: millimeters per texel at each point."""
    plain = atlas["plain"]; val = np.column_stack([plain, atlas["part"], atlas["texel"]]); img, hit = raster(atlas["uv"], atlas["tris"], val, size)
    P = img[hit]; p, part, texel = P[:, :3].astype(float), P[:, 3], P[:, 4]; n = len(p); lip, nail = atlas["lip"](p) * (part < 0.5), atlas["nail"](p) * (part == 1); m = p * [0, 1, 1] + np.abs(p) * [1, 0, 0]
    ref = Human(PLAIN); eye = np.array(ref.V[14598:14670].mean(0)); eye[0] = abs(eye[0]); near = lambda c, r, q=m: np.exp(-(((q - c) / r) ** 2).sum(-1))
    head = part < 0.5; hand = (part > 0.5) & (part < 1.5); mouth = atlas["mouth"]; nose = atlas["nose"]
    tone, red = rgb(spec["tone"]), rgb(spec.get("blush", "#c4685a")); lips = rgb(spec["lips"]); col = np.repeat(tone[None], n, 0)
    # broad color: the middle of the face is redder, the forehead yellower, the jaw a little cooler
    k = np.zeros(n)
    k += 0.34 * spec.get("cheeks", 1) * near(eye + [0.018, 0.004, -0.036], [0.024, 0.05, 0.019]); k += 0.30 * near(nose, [0.013, 0.02, 0.012]); k += 0.42 * near(atlas["ear"], [0.02, 0.022, 0.034]) * head
    k += 0.18 * near([0, mouth[1], mouth[2] - 0.034], [0.016, 0.03, 0.011]); k += 0.16 * near(eye + [0.001, -0.014, 0.001], [0.021, 0.03, 0.012])
    k += hand * (0.16 + 0.30 * atlas["knuckle"](p) + 0.12 * noise(p, 0.02, 5))
    k = np.clip(k * (1 + 0.35 * noise(p, 0.008, 1)) + 0.02 * noise(p, 0.03, 2) + 0.02 * noise(p, 0.004, 3), 0, 0.75)[:, None]
    col = col * (1 - k) + (tone * 0.42 + red * 0.58) * k
    warm = head * near([0, eye[1], eye[2] + 0.055], [0.06, 0.05, 0.028]); col += warm[:, None] * np.array([0.012, 0.01, -0.012])
    jaw = head * smooth(mouth[2] + 0.012, mouth[2] - 0.03, m[:, 2]) * smooth(-0.045, -0.075, m[:, 1]); beard = spec.get("shadow", 0) * head * jaw_mask(m, mouth, eye)
    col = col * (1 - 0.22 * beard[:, None]) + np.array([0.33, 0.33, 0.36]) * 0.22 * beard[:, None]; col *= 1 - 0.02 * jaw[:, None]
    under = near(eye + [-0.002, -0.012, -0.0165], [0.015, 0.03, 0.0055]); col = col * (1 - 0.10 * under[:, None]) + rgb("#9a6a70") * 0.10 * under[:, None]
    col *= (1 + (0.016 * noise(p, 0.005, 7) + 0.014 * noise(p, 0.03, 8)) * spec.get("pores", 1.0))[:, None]
    # freckles and a few moles
    f = spec.get("freckles", 0)
    if f:
        r = np.random.default_rng(spec.get("seed", 1)); hp = np.flatnonzero(head); w = near(eye + [0.008, -0.004, -0.028], [0.03, 0.05, 0.017], m[hp]) + 0.7 * near(nose + [0, 0.012, 0.012], [0.012, 0.03, 0.016], m[hp]) + 0.12
        c = hp[r.choice(len(hp), int(260 * f) + 1, replace=False, p=w / w.sum())]; d, i = cKDTree(p[c]).query(p, distance_upper_bound=0.003); rad = r.uniform(0.0004, 0.0010, len(c)); s = r.uniform(0.25, 0.8, len(c)); ok = np.isfinite(d)
        a = np.zeros(n); a[ok] = s[i[ok]] * smooth(1.35, 0.55, d[ok] / rad[i[ok]]); a *= f ** 0.3 * head * (1 - lip); col = col * (1 - 0.42 * a[:, None]) + rgb("#8a4f31") * 0.42 * a[:, None]
    # lips, with a soft border and fine upright lines
    line = noise(p * [1, 0.2, 0.14], 0.0011, 11, 2); l = np.clip(lip, 0, 1)[:, None]; inner = smooth(0.004, 0.0, np.abs(m[:, 2] - mouth[2]))[:, None]
    col = col * (1 - 0.86 * l) + lips * (1 + 0.05 * line[:, None]) * 0.86 * l; col *= 1 - 0.16 * l * inner
    d = atlas["deep"](p)[:, None] * head[:, None]; col = col * (1 - 0.85 * d) + lips * 0.42 * 0.85 * d      # between the lips
    # nails
    nk = np.clip(nail, 0, 1)[:, None]; col = col * (1 - nk) + (tone * 0.62 + rgb("#eab9ad") * 0.38 + 0.03) * nk
    # the edge of the lids, the inside of the eye corner, and the root line of the lashes
    lid = np.clip(atlas["lid"](p), 0, 1)[:, None]; col = col * (1 - 0.55 * lid) + rgb(spec.get("lash", "#3a2620")) * 0.55 * lid
    wet = np.clip(atlas["wet"](p), 0, 1)[:, None]; col = col * (1 - 0.7 * wet) + rgb("#c98579") * 0.7 * wet
    color = np.zeros((size, size, 3), np.float32); color[hit] = np.clip(col, 0.01, 0.97)
    # scalp: the color of the hair shines through near the hairline
    sc = atlas["scalp"](p)[:, None]; hc = rgb(spec["hair_root"]); st = np.clip(0.80 + 0.28 * noise(p * [1, 1, 0.35], 0.0006, 13, 1) * spec.get("pores", 1.0), 0, 1)[:, None]; col2 = color[hit] * (1 - 0.9 * sc * st) + hc * 0.9 * sc * st; color[hit] = col2
    # shine: forehead, nose, and lips are smoother than cheeks
    rough = np.full(n, 0.56); lip = lip * smooth(0.0255, 0.021, m[:, 0]); rough -= 0.10 * near(nose + [0, 0.01, 0.01], [0.014, 0.03, 0.024]) + 0.06 * warm + 0.17 * lip + 0.2 * nail + 0.25 * wet[:, 0]; rough += 0.03 * noise(p, 0.003, 21) + 0.02 * noise(p, 0.02, 22) + 0.05 * hand + 0.06 * beard
    # bumps, in millimeters
    r = np.random.default_rng(3); c = p[r.choice(n, min(n, 90000), replace=False)]; d, _ = cKDTree(c).query(p, k=2, workers=8); pores = np.clip(1 - d[:, 0] / 0.0005, 0, 1) ** 1.5
    strong = head * (0.35 + 0.8 * near(nose, [0.02, 0.03, 0.025]) + 0.5 * near(eye + [0.0, 0, -0.03], [0.03, 0.05, 0.02])) + (~head) * 0.3
    h = -0.030 * pores * strong * (1 - lip) * (1 - nail) + 0.035 * noise(p, 0.0016, 31, 2) * (1 - lip) * (1 - nail) + 0.05 * line * lip + hand * (1 - nail) * 0.055 * noise(p, 0.0022, 33, 2) - 0.12 * hand * atlas["crease"](p) + 0.12 * beard * 0.1 * noise(p, 0.0008, 35, 1)
    h = h * spec.get("pores", 1.0); H = np.zeros((size, size), np.float32); H[hit] = h; T = np.zeros((size, size), np.float32); T[hit] = texel; H = fill(H[..., None], hit)[..., 0]; R = np.zeros((size, size), np.float32); R[hit] = np.clip(rough, 0.2, 0.9)
    color, alpha = fill(color, hit), None
    if brow: y, x = np.nonzero(hit); ok = head & (np.abs(p[:, 2] - 1.607) < 0.03); color, H = brows(color, H, brow(p[ok], np.stack([(x[ok] + 0.5) / size, 1 - (y[ok] + 0.5) / size], -1)), size)
    T = np.where(hit, T, 0.4); gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(H, cv2.CV_32F, 0, 1, scale=1 / 8)
    N = np.dstack([-gx / T, gy / T, np.ones_like(H)]); N /= np.linalg.norm(N, axis=-1, keepdims=True); N[~hit] = [0, 0, 1]
    return (np.clip(color, 0, 1) * 255).astype(np.uint8), ((N * 0.5 + 0.5) * 255).round().astype(np.uint8), (np.clip(fill(R[..., None], hit)[..., 0], 0, 1) * 255).astype(np.uint8), hit


def jaw_mask(m, mouth, eye):
    """Where a beard grows."""
    low = smooth(mouth[2] + 0.014, mouth[2] + 0.002, m[:, 2] - 0.28 * np.maximum(m[:, 0] - 0.028, 0) * 1.6); under = smooth(-0.02, -0.045, m[:, 1]); neck = smooth(mouth[2] - 0.085, mouth[2] - 0.06, m[:, 2]); mustache = np.exp(-((m[:, 0] / 0.024) ** 4)) * smooth(mouth[2] + 0.024, mouth[2] + 0.012, m[:, 2])
    return np.maximum(low, mustache) * under * neck


def fill(img, hit):
    """Carries the color at the edge of each piece outward, so that no seams show."""
    i = ndimage.distance_transform_edt(~hit, return_distances=False, return_indices=True); return img[tuple(i)]


def brows(color, H, b, size):
    """b: strokes in texture coordinates (n, points, 2), widths in texels, color, and strength for each."""
    big = 2; layer = np.zeros((size * big, size * big), np.float32); under = np.zeros((size, size), np.float32)
    for pts, w, s in zip(b["strokes"], b["width"], b["strength"]):
        q = np.stack([pts[:, 0] * size, (1 - pts[:, 1]) * size], -1) - 0.5; one = q * big
        for a, c, t in zip(one, one[1:], np.linspace(1, 0.25, len(one) - 1)):
            cv2.line(layer, tuple(int(v * 16) for v in a), tuple(int(v * 16) for v in c), float(s * (0.6 + 0.4 * t)), max(1, int(round(w * size / 1024 * big * t))), cv2.LINE_AA, 4)
        for a in q: cv2.circle(under, tuple(int(round(v)) for v in a), max(2, int(w * size / 512)), 1.0, -1)
    a = np.clip(cv2.resize(layer, (size, size), interpolation=cv2.INTER_AREA) * 1.25, 0, 1); u = cv2.GaussianBlur(under, (0, 0), size / 340) * b.get("under", 0.35); c = rgb(b["color"])
    color = color * (1 - u[..., None]) + c * u[..., None]; color = color * (1 - a[..., None]) + c * 0.85 * a[..., None]; return color, H + 0.10 * a
