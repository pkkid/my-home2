"""Eyes, lashes, and eyebrow strokes."""
import numpy as np
from scipy.spatial import cKDTree
from body import EYE, along, rim
from skin import noise, rgb, smooth

IRIS = 0.415                         # the radius of the iris over that of the eyeball


def eyeball(h, side, IRIS=IRIS):
    """An eye that looks straight ahead: the ball with a sunken iris, and the clear cornea over it. Returns points, quads, uv for both, and the center and radius."""
    c = h.V[list(EYE)].mean(0) * [side, 1, 1]; R = np.linalg.norm(h.V[list(EYE)] - h.V[list(EYE)].mean(0), axis=1).mean() * 0.985; n = 20; ri = IRIS * R
    a0 = np.arcsin(IRIS); ring = [(np.sin(a) * R, np.cos(a) * R) for a in np.linspace(np.radians(80), a0, 6)]; deep = np.cos(a0) * R
    ring += [(ri * 0.985, deep - 0.0006), (ri * 0.80, deep - 0.0013), (ri * 0.55, deep - 0.0017), (ri * 0.30, deep - 0.0019), (0, deep - 0.0019)]
    ball = spin(ring, n, lambda r, y: r / R * 0.5 if y >= 0 else 1 - r / R * 0.5)
    top = deep + 0.17 * R; cap = [(ri * 1.05, np.sqrt(R * R - (ri * 1.05) ** 2) - 0.00005)] + [(ri * 1.02 * np.sin(b) , deep + (top - deep) * np.cos(b) ** 0.9 + 0.00012) for b in np.radians([80, 62, 44, 22, 0])]
    cornea = spin(cap, 16, lambda r, y: r / R * 0.5); put = lambda m: (m[0] * [1, 1, 1] + c, m[1], m[2]); return put(ball), put(cornea), c, R


def spin(profile, n, rad):
    P, UV, F, FU = [], [], [], []; rows = []
    for r, y in profile:
        k = 1 if r < 1e-9 else n; rows.append([len(P) + i for i in range(k)])
        for i in range(k): t = 2 * np.pi * i / n; P.append((r * np.cos(t), -y, r * np.sin(t))); q = rad(r, y); UV.append((0.5 + q * np.cos(t), 0.5 + q * np.sin(t)))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): j = (i + 1) % n; q = [a[i], a[j], b[j % len(b)], b[i % len(b)]]; F.append(list(dict.fromkeys(q)))
    return np.array(P), F, np.array(UV)


def eye_picture(spec, size=512):
    """The ball seen from the front: iris, pupil, and a white that is not white."""
    y, x = np.mgrid[0:size, 0:size]; x, y = (x + 0.5) / size * 2 - 1, 1 - (y + 0.5) / size * 2; r, a = np.hypot(x, y), np.arctan2(y, x); q = r / IRIS; p = np.stack([np.cos(a) * 0.05, np.sin(a) * 0.05, np.zeros_like(a)], -1).reshape(-1, 3)
    fib = noise(p, 0.0045, 3, 2).reshape(r.shape); fine = noise(p + np.stack([0 * a, 0 * a, r * 0.006], -1).reshape(-1, 3), 0.0016, 4, 2).reshape(r.shape); dark, light = rgb(spec["iris"][0]), rgb(spec["iris"][1])
    t = np.clip(0.42 + 0.30 * fib + 0.24 * fine + 0.45 * np.exp(-((q - 0.52) / 0.16) ** 2) - 0.75 * smooth(0.80, 1.0, q), 0, 1)[..., None]; iris = dark * (1 - t) + light * t; iris *= (1 - 0.55 * smooth(0.25, 0.95, y / IRIS) * 0.8)[..., None]; iris *= (1 - 0.94 * smooth(0.40, 0.345, q + 0.012 * fib))[..., None]
    v = np.abs(noise(np.stack([x * 0.05, y * 0.05, 0 * x], -1).reshape(-1, 3), 0.012, 5, 3)).reshape(r.shape); vein = np.exp(-(v / 0.035) ** 2) * smooth(0.55, 0.95, np.abs(x)); white = rgb("#e6dfd8") * np.ones((*r.shape, 1)); white = white * (1 - 0.16 * smooth(0.5, 0.98, np.abs(x))[..., None] * np.array([0.35, 1.0, 1.0])) ; white = white * (1 - 0.22 * vein[..., None] * np.array([0.2, 1, 1]))
    k = smooth(0.955, 1.055, q)[..., None]; out = iris * (1 - k) + white * k
    out *= (1 - 0.50 * smooth(0.10, 0.62, y))[..., None]                                  # the upper lid and its lashes keep light off the eye
    out *= (1 - 0.18 * smooth(-0.32, -0.6, y))[..., None]; return (np.clip(out, 0.004, 0.95) * 255).astype(np.uint8)


def lashes(h, spec, seed=1):
    """Fine curved hairs along the lids, as slim triangles. Returns points, faces, and how far along each hair a point is."""
    r = np.random.default_rng(seed); lines = rim(h); c = h.V[list(EYE)].mean(0); P, F, T = [], [], []; k = spec.get("lashes", 1.0)
    for name, many, long, lift in (("up", 40, 0.0082, 1), ("low", 24, 0.0042, -1)):
        t = np.sort(np.linspace(0.05, 0.985, many) + r.normal(0, 0.007, many)); root = along(lines[name], t)
        for q, s in zip(root, t):
            out = (q - c) / np.linalg.norm(q - c); fan = np.array([(s - 0.42) * (0.95 if lift > 0 else 0.8) + r.normal(0, 0.05), 0, 0]); L = long * k * (0.62 + 0.5 * np.sin(np.pi * min(s * 0.72 + 0.1, 1)) ** 1.0 + 0.12 * (s > 0.6)) * r.uniform(0.85, 1.1)
            d0 = out * [1, 1, 0.3] + fan + [0, -0.15, -0.12 * lift]; d1 = fan * 0.9 + [0, -0.42, 0.95 * lift]; d0 /= np.linalg.norm(d0); d1 /= np.linalg.norm(d1); q = q + out * 0.0002
            pts = [q, q + d0 * L * 0.45, q + d0 * L * 0.72 + d1 * L * 0.18, q + d0 * L * 0.86 + d1 * L * 0.46]; w = 0.00034 * (1.1 if lift > 0 else 0.7) * (0.8 + 0.2 * k); side = np.cross(d0, UP); side /= np.linalg.norm(side); i = len(P)
            P += [pts[0] - side * w, pts[0] + side * w, pts[1] - side * w * 0.8, pts[1] + side * w * 0.8, pts[2] - side * w * 0.45, pts[2] + side * w * 0.45, pts[3]]; T += [0, 0, .4, .4, .75, .75, 1]
            F += [[i, i + 1, i + 3, i + 2], [i + 2, i + 3, i + 5, i + 4], [i + 4, i + 5, i + 6]]
    P = np.array(P); n = len(P); m = P * [-1, 1, 1]; return np.concatenate([P, m]), F + [[i + n for i in f][::-1] for f in F], np.array(T * 2)
UP = np.array([0, 0, 1.0])


def brow_strokes(P, uv, spec, seed=2):
    """Hairs of both eyebrows as lines in the skin picture. P: points on the plain face, uv: where they lie in the picture."""
    b = spec["brow"]; r = np.random.default_rng(seed); arch, up, thick, long = b.get("arch", 1), b.get("up_mm", 0) / 1000, b.get("thick", 1), b.get("length", 1)
    line = np.array([[0.0115, 1.6058], [0.022, 1.6086 + 0.0010 * arch], [0.034, 1.6096 + 0.0024 * arch], [0.0445, 1.6072 + 0.0014 * arch], [0.0445 + 0.0085 * long, 1.6025]]); line[:, 1] += up; half = np.array([0.0028, 0.0034, 0.0030, 0.0019, 0.0006]) * thick
    front = (P[:, 1] < -0.09) & (np.abs(P[:, 2] - 1.607) < 0.025) & (np.abs(P[:, 0]) < 0.07); idx = np.flatnonzero(front); tree = cKDTree(P[idx][:, [0, 2]]); out = {"strokes": [], "width": [], "strength": [], "color": b["color"], "under": b.get("under", 0.30)}
    for side in (1, -1):
        for _ in range(int(230 * b.get("full", 1))):
            t = r.uniform(0, 0.97) ** 0.92; j = t * 4; i = int(j); f = j - i; c = line[i] * (1 - f) + line[i + 1] * f; w = half[i] * (1 - f) + half[i + 1] * f; along_ = line[i + 1] - line[i]; along_ /= np.linalg.norm(along_); o = r.uniform(-1, 1)
            lean = np.interp(t, [0, 0.12, 0.4, 1], [1.25, 0.75, 0.38, 0.12]) - o * 0.35 + r.normal(0, 0.10); across = np.array([-along_[1], along_[0]]); d = along_ * np.cos(lean) + across * np.sin(lean); L = np.interp(t, [0, 0.3, 1], [0.0062, 0.0074, 0.0056]) * r.uniform(0.7, 1.15); a = c + across * w * o - d * L * 0.35
            k = np.linspace(0, 1, 5)[:, None]; pts = a + d * L * k - across * 0.0009 * k ** 2 * np.sign(lean); pts = pts * [side, 1]; dist, n = tree.query(pts, k=6); ww = 1 / (dist + 1e-6); q = (uv[idx][n] * ww[..., None]).sum(1) / ww.sum(1)[:, None]
            out["strokes"].append(q); out["width"].append(0.5 * r.uniform(0.7, 1.1)); out["strength"].append(r.uniform(0.35, 0.8))
    return out


# ------------------------------------------------ the cartoon style (toon.py)

def eye_drawn(spec, iris=0.58, size=512):
    """A large, clear iris: dark at the rim and at the top, bright at the bottom, with one soft gleam. No veins."""
    y, x = np.mgrid[0:size, 0:size]; x, y = (x + 0.5) / size * 2 - 1, 1 - (y + 0.5) / size * 2; r, a = np.hypot(x, y), np.arctan2(y, x); q = r / iris; dark, light = rgb(spec["iris"][0]), rgb(spec["iris"][1])
    ray = 0.5 + 0.5 * np.sin(a * 34 + 2 * np.sin(a * 5)); t = np.clip(0.30 + 0.62 * smooth(0.45, -0.75, y / iris) + 0.10 * (ray - 0.5) * smooth(0.4, 0.6, q) - 0.62 * smooth(0.76, 1.0, q), 0, 1)[..., None]; col = dark * (1 - t) + light * t; col *= (1 - 0.96 * smooth(0.50, 0.45, q))[..., None]
    white = rgb("#efeae4") * np.ones((*r.shape, 1)); white *= (1 - 0.10 * smooth(0.6, 1.0, np.abs(x)))[..., None]; k = smooth(0.97, 1.03, q)[..., None]; out = col * (1 - k) + white * k; out *= (1 - 0.42 * smooth(0.14, 0.62, y))[..., None]
    for cx, cy, rad, s in ((-0.30, 0.34, 0.17, 0.92), (0.34, -0.40, 0.09, 0.35)): g = smooth(1.12, 0.88, np.hypot(x / iris - cx, y / iris - cy) / rad)[..., None] * s; out = out * (1 - g) + g
    return (np.clip(out, 0.004, 0.97) * 255).astype(np.uint8)


def fringe(h, spec):
    """Lashes as one soft dark band along the upper lid that grows toward the outer corner and ends in a small wing. Returns the same as lashes(), seven points for each piece."""
    lines = rim(h); c = h.V[list(EYE)].mean(0); R = np.linalg.norm(h.V[list(EYE)] - c, axis=1).mean(); P, F, T = [], [], []; many = 14; e = np.linspace(0.03, 0.995, many + 1); root = along(lines["up"], e); out = root - c; out /= np.linalg.norm(out, axis=1)[:, None]
    long = R * spec.get("lashes", 1.0) * (0.09 + 0.17 * e ** 1.5 + 0.13 * smooth(0.80, 1.0, e)); d = out * [1, 1, 0.4] + np.stack([0.9 * (e - 0.35), 0 * e - 0.25, 0.30 + 0.30 * e], -1); d /= np.linalg.norm(d, axis=1)[:, None]; low = root + out * 0.0009 - np.array([0, 0, 0.0005]); mid, top = low + d * long[:, None] * 0.5 + out * 0.0003, low + d * long[:, None]
    for i in range(many): j = len(P); P += [low[i], low[i + 1], mid[i], mid[i + 1], top[i], top[i + 1], (top[i] + top[i + 1]) / 2 + d[i] * long[i] * 0.10]; T += [0, 0, .4, .4, .75, .75, 1]; F += [[j, j + 1, j + 3, j + 2], [j + 2, j + 3, j + 5, j + 4], [j + 4, j + 5, j + 6]]
    P = np.array(P); n = len(P); return np.concatenate([P, P * [-1, 1, 1]]), F + [[i + n for i in f][::-1] for f in F], np.array(T * 2)


def brow_shape(P, uv, spec):
    """An eyebrow as one tapered stroke of the brush with clean edges: a few long lines beside each other."""
    b = spec["brow"]; arch, up, thick, long = b.get("arch", 1), b.get("up_mm", 0) / 1000, b.get("thick", 1), b.get("length", 1); from scipy.interpolate import PchipInterpolator; key = [0, 0.25, 0.5, 0.75, 1]; t = np.linspace(0, 1, 40)
    line = PchipInterpolator(key, np.array([[0.0125, 1.6058], [0.022, 1.6086 + 0.0010 * arch], [0.034, 1.6096 + 0.0024 * arch], [0.0445, 1.6072 + 0.0014 * arch], [0.0445 + 0.0085 * long, 1.6025]]) + [0, up])(t); half = PchipInterpolator(key, np.array([0.0019, 0.0030, 0.0027, 0.0016, 0.0002]) * thick)(t); way = np.gradient(line, axis=0); way /= np.linalg.norm(way, axis=1)[:, None]; across = np.stack([-way[:, 1], way[:, 0]], -1)
    near = np.flatnonzero((P[:, 1] < -0.09) & (np.abs(P[:, 2] - 1.607) < 0.025) & (np.abs(P[:, 0]) < 0.07)); tree = cKDTree(P[near][:, [0, 2]]); out = {"strokes": [], "width": [], "strength": [], "color": b["color"], "under": 0.0}
    for side in (1, -1):
        for o in np.linspace(-1, 1, 17):
            bow = half * np.sqrt(1 - 0.75 * np.exp(-t / 0.05)); pts = (line + across * (o * bow)[:, None]) * [side, 1]; dist, n = tree.query(pts, k=6); w = 1 / (dist + 1e-6); out["strokes"].append((uv[near][n] * w[..., None]).sum(1) / w.sum(1)[:, None]); out["width"].append(2.6); out["strength"].append(0.86 - 0.10 * abs(o))
    return out
