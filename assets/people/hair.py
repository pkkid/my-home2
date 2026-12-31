"""Grows a head of hair as a few hundred locks. Each one starts on the scalp, follows the way the hair is combed, falls under
its own weight, and rests on the head or shoulders. The strands themselves are in one small picture that all people share.
"""
import cv2, numpy as np
from scipy.spatial import cKDTree
from body import EYE, hairline
from skin import noise, smooth

UP = np.array([0, 0, 1.0]); COLS = 8
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Skull:
    """The head and shoulders as a soft body that locks cannot enter."""
    def __init__(self, h, ref, pad, over=None):
        F = [f for f, g, u in zip(h.faces, h.groups, h.uvs) if g == "body" and ref.V[f].mean(0)[2] > 1.28 and abs(ref.V[f].mean(0)[0]) < 0.26]; T = np.array([[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1)])
        V, R = h.V, ref.V; fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
        for k in range(3): np.add.at(N, T[:, k], fn)
        N = unit(N); w = np.array([[a, b, 1 - a - b] for a in np.linspace(0.08, 0.84, 4) for b in np.linspace(0.08, 0.92 - a, 3)]); self.p = np.einsum("wk,tkc->twc", w, V[T]).reshape(-1, 3); self.n = unit(np.einsum("wk,tkc->twc", w, N[T]).reshape(-1, 3)); self.r = np.einsum("wk,tkc->twc", w, R[T]).reshape(-1, 3)
        # Ears, eyes, and the mouth are left out where the skull is wanted, and the clothes make the shoulders thicker.
        ear = (np.abs(self.r[:, 0]) > 0.0745) & (self.r[:, 2] > 1.53) & (self.r[:, 2] < 1.625) & (np.abs(self.r[:, 1] + 0.045) < 0.05); outward = (self.n * unit(self.p - self.p[self.r[:, 2] > 1.55].mean(0))).sum(1) > 0.1; keep = (outward | (self.r[:, 2] < 1.5)) & ~((self.r[:, 1] < -0.12) & (self.r[:, 2] < 1.6) & (self.r[:, 2] > 1.5))
        self.ear = cKDTree(self.p[ear]) if ear.any() else None; self.p, self.n, self.r = self.p[keep], self.n[keep], self.r[keep]; self.neck = h.joint("neck")[2]; self.pad = pad * smooth(1.44, 1.40, self.r[:, 2])
        if over is not None:      # the clothes themselves take the place of the shoulders under them
            P, N = over; far, i = cKDTree(self.p).query(P); up = far < 0.08; P, N, r = P[up], N[up], self.r[i][up]; bare = cKDTree(P).query(self.p)[0] > 0.03; self.p, self.n, self.r = (np.concatenate([a[bare], b]) for a, b in ((self.p, P), (self.n, N), (self.r, r))); self.pad = np.concatenate([np.zeros(bare.sum()), np.full(len(P), 0.004)])
        self.tree = cKDTree(self.p)

    def at(self, q):
        """How far outside a point is, which way out, and where on the plain head that is."""
        d, i = self.tree.query(q, k=4); w = 1 / (d + 1e-4) ** 2; w /= w.sum(1, keepdims=True); n = unit((self.n[i] * w[..., None]).sum(1)); return ((q[:, None] - self.p[i]) * self.n[i] * w[..., None]).sum((1, 2)) - (self.pad[i] * w).sum(1), n, (self.r[i] * w[..., None]).sum(1)


def cut(style, p, s):
    """How low hair may hang at a place, on the plain body."""
    x, y = np.abs(p[:, 0]), p[:, 1]
    if style == "bob": side = smooth(0.043, 0.060, x + 0.9 * np.maximum(y + 0.105, 0)); return (s.get("fringe", 1.619) + 0.10 * x) * (1 - side) + (s.get("end", 1.505) + 0.010 * smooth(-0.02, 0.05, y)) * side
    if style == "long": return s.get("end", 1.335) + 0.035 * smooth(-0.04, -0.12, y)
    return np.full(len(p), 1.0)


def roots(skull, line, many, seed, dense=lambda r: np.ones(len(r))):
    """Evenly spread places on the scalp."""
    g = np.random.default_rng(seed); h = hairline(skull.r, line); ok = np.flatnonzero((h > 0.0005) & (skull.r[:, 2] > 1.5)); ok = g.permutation(ok); wish = dense(skull.r[ok]); P = skull.p[ok]; lo, hi = 0.001, 0.05
    for _ in range(12):
        gap = (lo + hi) / 2; tree = cKDTree(P); free = np.ones(len(ok), bool); chosen = []
        for i in range(len(ok)):
            if free[i]:
                chosen.append(i); free[tree.query_ball_point(P[i], gap / np.sqrt(wish[i]))] = False
                if len(chosen) > many: break
        if len(chosen) > many: lo = gap
        else: hi = gap
    c = ok[chosen]; return skull.p[c], skull.n[c], skull.r[c], h[c]


def comb(style, r, s):
    """Which way hair lies at a place on the plain head: direction, length in meters, weight (0 to 1), how high it lifts, and how much it holds its first direction."""
    x, y, z = r.T; n = len(r); out = unit(r - np.array([0, -0.05, 1.60])); side = np.sign(x) + (x == 0); top = smooth(1.640, 1.672, z); front = smooth(-0.075, -0.125, y); back = smooth(-0.03, 0.02, y); low = 1 - top
    D = np.zeros((n, 3))
    if style == "short":
        part = s.get("part", 0.032); over = -np.sign(part) * smooth(-0.004, 0.012, np.sign(part) * (part - x)) + np.sign(part) * smooth(0.004, -0.012, np.sign(part) * (part - x)) * 1.0
        D += np.stack([over * 0.9, 0.55 - 0.75 * front, 0.10 + 0.55 * front], -1) * top[:, None]; D += np.stack([side * 0.05, 0.42 + 0.2 * back, -1.0 + 0 * z], -1) * low[:, None]
        L = 0.030 + 0.026 * top + 0.010 * front * top - 0.008 * smooth(1.60, 1.55, z); lift = 0.0026 + 0.014 * top + 0.007 * front * top; return D, L * s.get("length", 1), 0.25 + 0 * z, lift, 0.75 * top + 0.35 * low
    if style == "tousled":
        crown = r - np.array([0.012, 0.012, 1.71]); D += unit(crown * [1, 1, 0.45]) * [1, 1, 1] + np.array([0.25, -0.15, 0.10]) * top[:, None] + np.stack([0 * x, 0 * x, -0.55 * low], -1)
        L = 0.034 + 0.030 * top + 0.012 * front * top - 0.008 * smooth(1.58, 1.54, z); return D, L * s.get("length", 1), 0.45 + 0 * z, 0.006 + 0.017 * top + 0.006 * low, 0.6 + 0 * z
    if style == "bob":
        crown = r - np.array([0.0, 0.004, 1.715]); fringe = smooth(-0.088, -0.108, y) * smooth(0.058, 0.046, np.abs(x)); D += unit(crown * [1, 1, 0.3]) + np.stack([0 * x, 0 * x, -0.4 - 0.6 * low], -1); D += fringe[:, None] * np.stack([-0.15 * x / 0.05, -1.0 + 0 * x, 0.1 + 0 * x], -1)
        L = np.where(fringe > 0.5, 0.16, 0.27); return D, L * s.get("length", 1), 0.8 + 0 * z, 0.004 + 0.009 * top + 0.006 * low * (1 - fringe), 0.3 + 0 * z
    if style == "long":
        part = s.get("part", 0.018); away = np.sign(x - part) + (x == part); D += np.stack([away * (0.95 * top + 0.12 * low), 0.35 - 0.25 * front + 0.30 * low + 1.1 * smooth(-0.095, -0.125, y) * np.exp(-((x - part) / 0.022) ** 2), 0.12 * top - 0.95 * low], -1)
        L = np.maximum(z - 1.31, 0.05) + 0.10; return D, L * s.get("length", 1), 0.95 + 0 * z, 0.004 + 0.009 * top + 0.006 * low, 0.25 + 0 * z
    raise SystemExit(f"No hair style called {style}")


SHAPE = {"short": dict(many=735, wide=0.0092, steps=4, wave=0.10, rough=0.16), "tousled": dict(many=580, wide=0.0102, steps=5, wave=0.55, rough=0.34), "bob": dict(many=430, wide=0.0130, steps=7, wave=0.05, rough=0.05), "long": dict(many=270, wide=0.0170, steps=11, wave=0.13, rough=0.05)}


def grow(h, ref, s, seed=1, over=None):
    """All locks of one person, as points, faces, uv, normals, and three values: how open to light, how much lighter or darker than average, and how far along."""
    style = s["style"]; q = {**SHAPE[style], **s.get("locks", {})}; line = s.get("hairline", {}); g = np.random.default_rng(seed); skull = Skull(h, ref, 0.014, over); k = h.V[h.body, 2].max() / 1.7; k = (skull.p[:, 2].max() - h.joint("neck")[2]) / (ref.V[ref.body, 2].max() - ref.joint("neck")[2])
    dense = lambda r: 1 + (2.2 if style == "long" else 1.3) * smooth(0.016, 0.0, hairline(r, line)) + (1.0 * smooth(1.63, 1.68, r[:, 2]) if style != "short" else 0.2 * smooth(1.63, 1.68, r[:, 2])) + ((7 if style == "long" else 2.6) * np.exp(-((r[:, 0] - s.get("part", 0.018 if style == "long" else 0.032)) / 0.011) ** 2) * smooth(0.01, -0.03, r[:, 1]) * (r[:, 2] > 1.64) if style in ("long", "short") else 0)
    p, n, r, edge = roots(skull, line, q["many"], seed, dense); m = len(p); D, L, weight, lift, hold = comb(style, r, s); L = L * k * g.uniform(0.82, 1.12, m); lift = lift * k
    layer = g.uniform(0, 1, m) ** 0.8; order = np.argsort(np.argsort(edge)) / m; layer = np.clip(0.55 * layer + 0.45 * order, 0, 1); lift = 0.0034 + lift * (0.25 + 0.75 * layer); D = unit(D); D = unit(D + g.normal(0, q["rough"], (m, 3))); D = unit(D - n * (D * n).sum(1, keepdims=True) * 0.9 + n * 0.32); steps = q["steps"]; ds = L / steps
    over_ = unit(D - n * (D * n).sum(1, keepdims=True)) * (0.007 * smooth(1.645, 1.665, r[:, 2]) * (np.abs(r[:, 0] - s.get("part", 0.018)) < 0.03) * (style == "long"))[:, None]      # at the parting, both sides start a little beyond it, so no gap is left
    path = [p - n * 0.0008 - over_]; norms = [n]; d = D; pos = path[0].copy(); wave = g.uniform(0, 2 * np.pi, m); freq = g.uniform(0.8, 1.25, m) * (2 * np.pi / (0.052 if style == "long" else 0.040)); sub = 3
    for i in range(steps * sub):
        t = (i + 1) / (steps * sub); far, out, here = skull.at(pos); want = unit(comb(style, here, s)[0]) if style in ("short", "long", "bob") else D; fall = weight * smooth(0.0, 0.55, t); want = unit(want * (1 - fall)[:, None] - UP * fall[:, None]); keep = (hold * (1 - 0.5 * t))[:, None]; d = unit(d * (0.55 + 0.4 * keep) + want * (0.45 - 0.4 * keep))
        w = q["wave"] * np.sin(wave + freq * L * t) * smooth(0.05, 0.4, t); across = unit(np.cross(d, out)); step = unit(d + across * w[:, None] + out * (0.6 * q["wave"] * np.cos(wave + freq * L * t) * smooth(0.05, 0.4, t))[:, None]) * (ds / sub)[:, None]; pos = pos + step
        need = lift * (smooth(0, 0.35, t) if style != "bob" else smooth(0, 0.3, t)) * (1 - (0.35 * smooth(0.7, 1, t) if style in ("bob",) else 0.0)); far, out, here = skull.at(pos); push = np.maximum(need - far, 0)
        if style in ("bob", "short"): push = push - np.maximum(far - need * 1.25, 0) * 0.35 * (far < 0.05)             # these lie close to the head
        if style == "long": push = push - np.maximum(far - need * 1.2, 0) * 0.30 * (far < 0.05) * (pos[:, 2] > skull.neck)
        pos = pos + out * push[:, None]; d = unit(d + out * (push / np.maximum(ds / sub, 1e-5))[:, None] * 0.25)
        path.append(pos.copy()); norms.append(out)
    path, norms = np.array(path), np.array(norms)
    for _ in range(4): path[1:-1] = path[1:-1] * 0.5 + (path[:-2] + path[2:]) * 0.25
    path, norms = trim(path, norms, lambda q: (q - h.joint("neck")) / k + ref.joint("neck"), style, s, g.normal(0, 0.006 if style == "bob" else 0.016, m)); T = steps + 1
    for i in range(1, T): far, out, _ = skull.at(path[i]); path[i] += out * np.maximum((0.0012 if i == 1 else 0.0020) + 0.0022 * layer - far, 0)[:, None]      # no part of a lock may lie under the skin
    P, N, UV, C, F = [], [], [], [], []; mid = skull.p[skull.r[:, 2] > 1.6].mean(0)
    tint = g.normal(0, 1, m); col = g.integers(0, COLS - 1, m); flip = g.integers(0, 2, m); tilt = g.normal(0, 0.22, m); size = g.uniform(0.75, 1.25, m) * q["wide"] * k; low = smooth(1.66, 1.63, r[:, 2]) * (style == "short"); size = size * (1 - 0.22 * low) * (0.62 + (0.24 if style == "long" else 0) + (0.14 if style == "long" else 0.38) * smooth(0.0, 0.012, edge)); tint = tint * (1 - 0.6 * low); part = s.get("part", 0.018 if style == "long" else 0.032); size = size * (1 - 0.35 * np.exp(-((r[:, 0] - part) / 0.008) ** 2) * (style == "short"))
    for j in range(m):
        c, o = path[:, j], norms[:, j]; t = np.linspace(0, 1, T); tan = unit(np.gradient(c, axis=0)); a = unit(np.cross(tan, o)); a = unit(a * np.cos(tilt[j]) + o * np.sin(tilt[j])); nn = unit(np.cross(a, tan)); w = size[j] * np.interp(t, [0, 0.15, 0.55, 0.85, 1], [0.95 if style == "long" else 0.75, 1, 1, 0.72, 0.30]) / 2; i0 = len(P); u0, u1 = (col[j] + 0.02) / COLS, (col[j] + 0.98) / COLS
        if flip[j]: u0, u1 = u1, u0
        sphere = unit(c - mid); open_ = np.clip(0.30 + 0.70 * (layer[j] * 0.55 + 0.45 * smooth(0, 0.6, t)), 0, 1); open_ = open_ * (1 - 0.9 * low[j]) + 0.62 * 0.9 * low[j]
        for b in range(T):
            for e in (-1, 1): P.append(c[b] + a[b] * w[b] * e); N.append(unit(0.55 * o[b] + 0.45 * sphere[b] + 0.16 * nn[b] + a[b] * e * 0.22)); UV.append((u0 + (u1 - u0) * (e + 1) / 2, 1 - t[b])); C.append((open_[b], 0.5 + 0.075 * tint[j], t[b]))      # all locks share the roundness of the head, so they read as one head of hair
        for b in range(T - 1): q0 = i0 + b * 2; F.append([q0, q0 + 1, q0 + 3, q0 + 2])
    return np.array(P), F, np.array(UV), np.array(N), np.clip(np.array(C), 0, 1)


def trim(path, norms, plain, style, s, jitter):
    """Cuts every lock where it passes the line of the haircut, and spaces its points evenly again."""
    n, m = path.shape[:2]; steps = (n - 1) // 3 + 1; out, outn = np.zeros((steps, m, 3)), np.zeros((steps, m, 3))
    for j in range(m):
        c = path[:, j]; q = plain(c); low = q[:, 2] < cut(style, q, s) + jitter[j]; low[:3] = False; end = float(np.argmax(low)) if low.any() else n - 1.0; t = end * np.linspace(0, 1, steps) ** (1.7 if style == "long" else 1.15); i = np.minimum(t.astype(int), n - 2); f = (t - i)[:, None]
        out[:, j] = c[i] * (1 - f) + c[i + 1] * f; outn[:, j] = norms[i, j] * (1 - f) + norms[i + 1, j] * f
    return out, outn


def cap(h, ref, line, spread=0.0016):
    """The dark ground under the locks: the scalp itself, a little thicker."""
    F = [f for f, g, u in zip(h.faces, h.groups, h.uvs) if g == "body" and h.vt[u].mean(0)[0] > 0.63 and 0.14 < h.vt[u].mean(0)[1] < 0.83 and hairline(ref.V[f], line).min() > 0.009 and not (np.abs(ref.V[f]).mean(0)[0] > 0.0765 and ref.V[f].mean(0)[2] < 1.62)]
    ids, inv = np.unique(np.concatenate([np.array(f) for f in F]), return_inverse=True); it = iter(inv); F = [[int(next(it)) for _ in f] for f in F]; V, R = h.V[ids], ref.V[ids]; N = np.zeros_like(V)
    for f in F: N[f] += np.cross(V[f[2]] - V[f[0]], V[f[3 % len(f)]] - V[f[1]]) if len(f) > 3 else np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
    N = unit(N); e = hairline(R, line); P = V + N * (spread * smooth(0.004, 0.02, e))[:, None] + N * 0.0004; a = np.arctan2(R[:, 0], -(R[:, 1] + 0.05)); UV = np.stack([(COLS - 1 + 0.5 + 0.46 * np.sin(a * 3)) / COLS, 0.35 + 0.6 * np.clip((R[:, 2] - 1.52) / 0.2, 0, 1)], -1)
    return P, F, UV, N, np.stack([np.full(len(P), 0.34), np.full(len(P), 0.42), np.zeros(len(P))], -1)


def strands(size=1024, seed=5):
    """The picture of the strands. Each of its columns is one lock, the root at the top. Gray: light and dark strands. Alpha: where there is hair. The last column is closed, for the ground."""
    g = np.random.default_rng(seed); big = 2; H, W = size * big, size * big; w = W // COLS; gray, alpha, bump = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for c in range(COLS):
        last = c == COLS - 1; many = [210, 180, 190, 150, 165, 120, 80, 700][c]; tile = [np.zeros((H, w), np.float32) for _ in range(3)]
        for i in range(many):
            u = g.uniform(0.03, 0.97) if last else 0.5 + np.clip(g.normal(0, 0.23), -0.46, 0.46); end = 1.02 if last else np.clip(g.normal(0.90, 0.09) - 0.75 * abs(u - 0.5) ** 1.5, 0.35, 0.995); start = 0 if last or g.uniform() < 0.93 else g.uniform(0, 0.3); t = np.linspace(start, end, 26); a, b = g.uniform(0, 6.28, 2); drift = g.normal(0, 0.05)
            x = u + drift * (t - start) + 0.018 * np.sin(a + t * g.uniform(3, 7)) + 0.006 * np.sin(b + t * 17); x = 0.5 + (x - 0.5) * np.interp(t, [0, 0.6, 1], [1, 1, 0.66 if not last else 1]); x = np.clip(x, 0.02, 0.98); v = np.clip(0.5 + 0.17 * g.normal(), 0.10, 0.95); wide = g.uniform(1.4, 3.4) * big / 2 * (1.3 if last else 1.1); pts = np.stack([x * w, t * H], -1)
            for q, (e, f) in enumerate(zip(pts, pts[1:])):
                thick = max(1, int(round(wide * (1 - 0.6 * (q / 25) ** 2.5)))); a0, a1 = (tuple(int(k_ * 16) for k_ in e), tuple(int(k_ * 16) for k_ in f)); cv2.line(tile[0], a0, a1, float(v), thick, cv2.LINE_AA, 4); cv2.line(tile[1], a0, a1, 1.0, thick, cv2.LINE_AA, 4)
        gray[:, c * w:(c + 1) * w], alpha[:, c * w:(c + 1) * w] = tile[0], tile[1]
    alpha[:, (COLS - 1) * w:] = 1; solid = alpha > 0.4; from scipy import ndimage as nd
    ix = nd.distance_transform_edt(~solid, return_distances=False, return_indices=True); gray = np.where(solid, gray, gray[tuple(ix)]); gray = 0.8 * gray + 0.2 * cv2.GaussianBlur(gray, (0, 0), 6); gx = cv2.Sobel(cv2.GaussianBlur(gray, (0, 0), 1.6), cv2.CV_32F, 1, 0, scale=1 / 8)
    small = lambda a: cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA); gray, alpha, gx = small(gray), small(alpha), small(gx); nx = np.clip(-gx * 6, -0.65, 0.65); N = np.dstack([nx, 0 * nx, np.sqrt(1 - nx ** 2)]); return (np.clip(gray, 0, 1) * 255).astype(np.uint8), (np.clip(alpha, 0, 1) * 255).astype(np.uint8), ((N * 0.5 + 0.5) * 255).astype(np.uint8)
