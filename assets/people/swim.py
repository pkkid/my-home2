"""Swimwear for the shower and the tub: plain, opaque cloth with hems, cut from the smoothed surface of the body a little above it. The skin beside it ends just inside
its edges, so nothing lies below the cloth. In an outfit, "swim" at the top is "none" (only trunks) or "top" (a sporty top with wide straps), and at the bottom "high" makes
high-waisted shorts of it. Without "swim" at the bottom it is the usual shorts of finish.py, for swim trunks.
"""
import numpy as np
from scipy.spatial import cKDTree
from rig import IX, arms
from shape import ids, normals, unit
from skin import smooth

LIGHT, DARK = (0.90, 0.96), (0.972, 0.96)      # plain spots in the picture of the clothes: the colors of the socks and laces that nobody wears here
softly = lambda a, b, r: 0.5 * (a + b - np.sqrt((a - b) ** 2 + r * r))      # the smaller of two, without a corner


def clip(T, f, *parts):
    """Cuts triangles along the line where f is 0 and keeps where it is above. Returns the triangles, everything that belongs to points, and the pieces of the new edge."""
    n = len(f); new, extra, out, edge = {}, [], [], []
    def on(a, b):
        q = (min(a, b), max(a, b))
        if q not in new: new[q] = n + len(extra); extra.append((*q, f[q[0]] / (f[q[0]] - f[q[1]])))
        return new[q]
    for t in np.asarray(T).tolist():
        up = [f[i] > 0 for i in t]; many = sum(up)
        if many == 3: out.append(t); continue
        if not many: continue
        s = up.index(many == 1); a, b, c = t[s], t[(s + 1) % 3], t[(s + 2) % 3]; x, y = on(a, b), on(a, c)      # a is alone on its side
        if many == 1: out.append([a, x, y]); edge.append((x, y))
        else: out += [[x, b, c], [x, c, y]]; edge.append((y, x))
    e = np.array(extra) if extra else np.zeros((0, 3)); i, j, w = e[:, 0].astype(int), e[:, 1].astype(int), e[:, 2:]; full = [np.concatenate([p, p[i] * (1 - w) + p[j] * w]) for p in parts]
    used = np.unique(out); at = np.full(n + len(e), -1); at[used] = np.arange(len(used)); return at[np.array(out)], [p[used] for p in full], [(at[a], at[b]) for a, b in edge]


def rings(edge):
    """The pieces of an edge as closed lines."""
    go = dict(edge); out = []
    while go:
        a, b = go.popitem(); line = [a]
        while b in go: line.append(b); b = go.pop(b)
        if len(line) > 8 and b == a: out.append(line)
    return out


def plain(P, N, J, k):
    """The front of the chest as one simple, round shape without any detail, like a display dummy: how far it stands out is a smooth function of side and height."""
    x, z, y = P[:, 0] / (0.13 * k), (P[:, 2] - J("arm_l")[2]) / k, P[:, 1]; use = (N[:, 1] < -0.1) & (np.abs(x) < 1.12) & (z < 0.02) & (z > -0.32); t = (z + 0.15) / 0.17; A = np.stack([(x ** 2) ** a * t ** b for a in range(3) for b in range(5)], -1)
    d, _ = cKDTree(P[use]).query(P[use], k=7); w = d.mean(1); c = np.linalg.lstsq(A[use] * w[:, None], y[use] * w, rcond=None)[0]; much = smooth(0.0, -0.06, z) * smooth(-0.31, -0.24, z) * smooth(1.08, 0.72, np.abs(x)) * (N[:, 1] < 0.35) * (y < J("arm_l")[1] + 0.02 * k); Q = P.copy(); Q[:, 1] = y + (A @ c - y) * much; return Q


def bare(h, M, NB, W0):
    """The surface of the body from the neck down, without arms below the shoulder: points, normals, bones, triangles. Rounder than the model, so it is as plain as the rest of the character."""
    from finish import finer, soften
    a = arms(np.arange(len(h.V))); neck, low = M[IX["neck"], 2, 3] + 0.05 * h.scale / 0.1, 0.0; use = [f for f, g in zip(h.faces, h.groups) if g == "body" and h.V[f, 2].max() < neck and h.V[f, 2].min() > low and not (a[list(f)] > 0.93).all()]; v = np.unique([i for f in use for i in f]); new = {i: j for j, i in enumerate(v)}
    P, F = h.V[v].copy(), np.array([[new[i] for i in f] + [-1] * (4 - len(f)) for f in use]); k = h.scale / 0.1; J = lambda b: M[IX[b], :3, 3]; N = NB[v]
    front = (N[:, 1] < 0.1) & (P[:, 2] > J("hips")[2] - 0.12 * k) & (P[:, 2] < J("arm_l")[2]) & (np.abs(P[:, 0]) < 0.17 * k); from shape import loops; open_ = {str(i): l for i, l in enumerate(loops(F))}; smooth_ = soften(P, F, open_, 34); P[front] = smooth_[front]; P = plain(P, normals(P, F), J, k); P = soften(P, F, open_, 5)
    P, F, _, W, _ = finer(P, F, np.zeros((len(F), 4, 2)), W0[v], {}); T = np.array([[f[0], f[j], f[j + 1]] for f in F for j in (1, 2)]); return P, normals(P, F), W, T


class Cut:
    """Where the pieces lie. Every function is above 0 on the cloth, in meters."""
    def __init__(self, h, M, top, bottom):
        self.k = k = h.scale / 0.1; self.top, self.bottom = top, bottom; J = lambda b: M[IX[b], :3, 3]; self.high = J("arm_l")[2]; self.wide = abs(J("arm_l")[0]); self.hip = J("thigh_l")[2]; self.mid = J("arm_l")[1]
    def upper(self, P):
        k, c = self.k / 1000, self.top; x, z = np.abs(P[:, 0]), P[:, 2] - self.high; front = P[:, 1] < self.mid; scoop = np.where(front, c.get("scoop_mm", 48), c.get("back_mm", 30)) * k; s = self.wide - c.get("shoulder_mm", 26) * k
        neck = -softly(-(x - (s - c.get("strap_mm", 52) * k)), -(-scoop - z), 0.03 * self.k); arm = -softly(-(s - x), -(-c.get("pit_mm", 78) * k - z), 0.03 * self.k); return softly(softly(neck, arm, 0.004), z + c.get("long_mm", 205) * k, 0.002)
    def lower(self, P):
        k, c = self.k / 1000, self.bottom; z = P[:, 2] - self.hip; return softly(c.get("waist_mm", 135) * k - z, z + (c.get("leg_mm_down", 84)) * k - 0.12 * np.abs(P[:, 0]), 0.002)


def sheet(cloth, body, f, gap, k, layer, bars=None):
    """One piece of cloth with its stripes and a narrow band around every edge."""
    P, N, W, T = body; Q = P + N * gap; T, (Q, N, W), edge = clip(T, f, Q, N, W); N = unit(N); cell = 0.016; at = lambda q: np.column_stack([np.arctan2(q[:, 0], -q[:, 1]) * 0.15, q[:, 2]]) / cell
    parts = [(T, Q, N, W, LIGHT)]
    if bars:      # one straight cut after the other from the bottom up: a stripe is hardly wider than a triangle
        every, wide = bars["every_mm"] / 1000 * k, bars["wide_mm"] / 1000 * k; low, high = Q[:, 2].min(), Q[:, 2].max(); parts, rest = [], (T, Q, N, W)
        for i, z in enumerate(z for n in range(int((high - low) / every) + 2) for z in (low + (n + 0.5) * every - wide / 2, low + (n + 0.5) * every + wide / 2)):
            if not len(rest[0]): break
            cut = rest[1][:, 2] - z; sides = []
            for sign in (-1, 1): g = sign * cut + 1e-7; sides.append((lambda t, q, _: (t, *q))(*clip(rest[0], g, *rest[1:])) if (g[rest[0]].max() > 0) else (rest[0][:0], *rest[1:]))
            if len(sides[0][0]): parts.append((*sides[0], DARK if i % 2 else LIGHT))
            rest = sides[1]
        if len(rest[0]): parts.append((*rest, LIGHT))
    for t, q, n, w, spot in parts: cloth.add(q, unit(n), np.tile(spot, (len(q), 1)), (layer / 8, 0.8, 0, 1), w, t, UV2=at(q))
    bind(cloth, Q, N, W, edge, k, layer)


def bind(cloth, Q, N, W, edge, k, layer):
    """A narrow dark band that lies around every edge."""
    for r in rings(edge):
        L, n, w = Q[r], N[r], W[r]
        for _ in range(6): L = 0.5 * L + 0.25 * (np.roll(L, 1, 0) + np.roll(L, -1, 0))
        step = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]); many = max(24, int(step[-1] / (0.011 * k))); pick = np.unique(np.searchsorted(step, np.linspace(0, step[-1], many, endpoint=False)).clip(0, len(L) - 1)); L, n, w = L[pick], unit(n[pick]), w[pick]; t = unit(np.roll(L, -1, 0) - np.roll(L, 1, 0)); side = unit(np.cross(n, t)); c = np.linspace(0, 2 * np.pi, 9)[:-1]; m = len(L)
        R = (L[:, None] + side[:, None] * (0.0058 * k * np.sign(np.cos(c)) * np.abs(np.cos(c)) ** 0.6)[None, :, None] + n[:, None] * (0.0021 * k * np.sin(c) - 0.0006 * k)[None, :, None]); F = [[i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) % m * 8 + (j + 1) % 8, (i + 1) % m * 8 + j] for i in range(m) for j in range(8)]; R = R.reshape(-1, 3); f0 = F[2]; F = F if np.cross(R[f0[2]] - R[f0[0]], R[f0[3]] - R[f0[1]]) @ (R[f0[0]] - L[0]) > 0 else [f_[::-1] for f_ in F]
        cloth.add(R, normals(R, F), np.tile(DARK, (len(R), 1)), (layer / 8, 0.5, 0, 1), np.repeat(w, 8, 0), F, UV2=np.zeros((len(R), 2)))


def trunks(cloth, P, N, W, F, UV, G, i, u, uv2, k, layer, rubbed):
    """The shorts, cut straight above the loose edges of the pattern, with a band at the waist and the legs. Returns the height of the waist."""
    low, high = P[:, 2].min() + 0.030 * k, P[:, 2].max() - 0.014 * k; f = np.minimum(P[:, 2] - low, high - P[:, 2]); three = lambda F: np.array([[q[0], q[j], q[j + 1]] for q in (ids(q) for q in F) for j in range(1, len(q) - 1)])
    T, (p, n, w, a, b), _ = clip(three(G), f[i], P[i], N[i], W[i], u, uv2); cloth.add(p, unit(n), a, (layer / 8, rubbed, 0, 1), w, T, UV2=b); _, (p, n, w), edge = clip(three(F), f, P, N, W); bind(cloth, p, n, w, edge, k, layer); return high


def drawstring(cloth, P, N, W, waist, k):
    """Two short ends and a bow, on the front of the trunks."""
    from finish import tube
    front = P[(np.abs(P[:, 0]) < 0.02) & (N[:, 1] < -0.3)]; t = cKDTree(P); y = lambda x, z: P[t.query([x, front[np.abs(front[:, 2] - z).argmin(), 1], z])[1]]
    for s in (-1, 1):
        bow = [(0, 0), (0.012, 0.007), (0.026, 0.006), (0.030, -0.002), (0.018, -0.006), (0, 0)]; end = [(0, 0), (0.006, -0.016), (0.011, -0.036), (0.010, -0.058)]
        for line in (bow, end):
            q = np.array(line, float) * k; f = np.linspace(0, 1, 13); x, z = (np.interp(f, np.linspace(0, 1, len(q)), q[:, i]) for i in (0, 1)); L = np.array([[s * a, y(s * a, waist + b)[1] - 0.0042 * k, waist + b] for a, b in zip(x, z)]); L[1:-1] = 0.5 * L[1:-1] + 0.25 * (L[:-2] + L[2:]); A, B, C = tube(L, 0.0019 * k, 6); cloth.add(A, B, np.tile(DARK, (len(A), 1)), (0.125, 0, 0, 1), np.tile(W[t.query(L[0])[1]], (len(A), 1)), C, UV2=np.zeros((len(A), 2)))


def skin_uv(b, P, M):
    """A plain patch of the arm's picture, again and again (legs in finish.py does the same)."""
    import cv2
    pic = np.zeros((512, 512), np.uint8); [cv2.fillConvexPoly(pic, (b.uv[t] * 512).round().astype(np.int32), 1) for t in b.tris if b.keys[t[0], 2] == 2]; _, far, _, at = cv2.minMaxLoc(cv2.distanceTransform(pic, cv2.DIST_L2, 5)); fold = lambda x: np.abs((x / 2) % 1 * 2 - 1); return np.array(at) / 512 + (np.column_stack([fold(np.arctan2(P[:, 0], -P[:, 1]) / np.pi * 4), fold(P[:, 2] / 0.10)]) - 0.5) * far / 512
