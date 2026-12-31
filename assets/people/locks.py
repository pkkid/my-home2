"""Hair for the cartoon style: a head of hair made of a few dozen thick, tapered locks that lie side by side, over a closed layer that keeps the scalp
covered. The strands are only suggested, by the shared picture of hair and by the grooves between the locks.

A haircut is a field: for a place `u` from the front edge to the middle of the back (0 to 1), one side at a time, and a way `t` from the parting to the
end, it says where the surface of the hair is. New haircuts only need a new field. Everything is measured on the head as it is, after toon.py.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from body import EYE, hairline
from hair import COLS, Skull
from skin import smooth

UP = np.array([0, 0, 1.0]); unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Head:
    """The skull as a distance from its middle in every direction, without ears."""
    def __init__(self, h, ref, skull):
        self.skull = skull; r, p = skull.r, skull.p; eye = h.V[list(EYE)].mean(0); self.eye = eye * [1, 1, 1]; top = p[r[:, 2] > 1.60]; self.high = p[:, 2].max(); self.k = (self.high - eye[2]) / 0.1137
        ok = (r[:, 2] > 1.52) & ~((np.abs(r[:, 0]) > 0.0745) & (r[:, 2] < 1.625) & (np.abs(r[:, 1] + 0.045) < 0.05)); self.mid = np.array([0, (top[:, 1].min() + top[:, 1].max()) / 2, eye[2] + 0.012 * self.k]); q = p[ok] - self.mid; self.far = np.linalg.norm(q, axis=1); self.tree = cKDTree(q / self.far[:, None])
    def at(self, d):
        """Distance from the middle to the skin in the directions d."""
        a, i = self.tree.query(d.reshape(-1, 3), k=40); w = np.exp(-(a / 0.16) ** 2) + 1e-9; return ((self.far[i] * w).sum(1) / w.sum(1)).reshape(d.shape[:-1])


def bob(head, s, side, u, t):
    """A bob with a soft parting. u, t: arrays of the same form. Lengths in millimeters on a head of plain size."""
    k = head.k / 1000; part = s.get("part_mm", 8) * k; u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float)); lead = np.radians(np.interp(u, [0, 0.12, 0.3, 0.6, 1], [s.get("front_deg", 54), 72, 100, 138, 180]))
    # Where it starts: along the parting from the forehead to the crown, and around the crown for the back.
    line = np.interp(u, [0, 0.45, 1], [s.get("forehead_deg", 42), 82, 116]); a = np.radians(line); start = unit(np.stack([part * 9 + 0 * a, -np.cos(a), np.sin(a)], -1) * [1, 1, 1]); start[..., 0] = part / head.at(start) + side * (0.002 if s.get("smooth") else 0.010)
    start = unit(start); end = np.stack([side * np.sin(lead), -np.cos(lead), 0 * lead + s.get("turn", -0.10)], -1); end = unit(end)
    # Over the skull, then straight down.
    over = np.clip(t / s.get("bend", 0.50), 0, 1); ang = np.arccos(np.clip((start * end).sum(-1), -1, 1))[..., None]; o = over[..., None]; d = unit((np.sin((1 - o) * ang) * start + np.sin(o * ang) * end) / np.maximum(np.sin(ang), 1e-6))
    crown = s.get("crown_mm", 5) * k * np.exp(-((over - 0.22) / 0.22) ** 2) * smooth(0.1, 0.6, u); puff = s.get("puff_mm", 13) * k; root = s.get("root_mm", 5) * k; lift = root + (puff - root) * smooth(0, 0.42, over) + 5 * k * np.exp(-((over - 0.24) / 0.16) ** 2) * smooth(0.35, 0, u); P = head.mid + d * (head.at(d) + lift + crown)[..., None]
    fall = np.clip((t - s.get("bend", 0.50)) / (1 - s.get("bend", 0.50)), 0, 1); hem = head.eye[2] - (s.get("end_mm", 122) + s.get("back_mm", -8) * smooth(0.25, 0.9, u) + s.get("front_mm", 2) * smooth(0.35, 0, u)) * k; base = head.mid + end * (head.at(end) + puff)[..., None]; way = unit(end * [1, 1, 0])
    wide = s.get("swing_mm", 6) * np.sin(np.pi * np.clip(fall * 1.15, 0, 1)) - s.get("tuck_mm", 22) * smooth(0.45, 1.0, fall); back = smooth(0.55, 1.0, u) * smooth(0.1, 1, fall) * s.get("nape_mm", 16); down = base + way * ((wide - back) * k)[..., None]; down[..., 2] = base[..., 2] + (hem - base[..., 2]) * fall
    return np.where((t < s.get("bend", 0.50))[..., None], P, down)


FIELDS = {"bob": bob}


def surface(head, s, side, n=33, m=33):
    """The field, smoothed along the hair and kept outside of head and clothes. Returns a function of u and t for places, and one for the way out."""
    U, T = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); G = FIELDS[s["style"]](head, s, side, U, T)
    for _ in range(3): G[:, 1:-1] = 0.5 * G[:, 1:-1] + 0.25 * (G[:, 2:] + G[:, :-2])
    gap = s.get("gap_mm", 3.5) / 1000 * head.k
    for _ in range(3):
        far, out, _ = head.skull.at(G.reshape(-1, 3)); G = G + (out * np.maximum(gap - far, 0)[:, None] * (far > -0.05)[:, None]).reshape(G.shape); G[1:-1] = 0.5 * G[1:-1] + 0.25 * (G[2:] + G[:-2]); G[:, 1:-1] = 0.6 * G[:, 1:-1] + 0.2 * (G[:, 2:] + G[:, :-2])
    du, dt = np.gradient(G, axis=0), np.gradient(G, axis=1); N = unit(np.cross(du, dt)); N = N * np.sign((N * (G - head.mid * [1, 1, 1])).sum(-1).mean())
    from scipy.ndimage import map_coordinates
    def read(A): return lambda u, t: np.stack([map_coordinates(A[..., i], [np.clip(u, 0, 1) * (n - 1), np.clip(t, 0, 1.08) * (m - 1)], order=3, mode="nearest") for i in range(3)], -1)
    place, out = read(G), read(N); last = G[:, -1] - G[:, -3]
    def beyond(u, t): p = place(u, t); more = np.maximum(t - 1, 0) * (m - 1) / 2; return p + np.stack([np.interp(np.clip(u, 0, 1), np.linspace(0, 1, n), last[:, i]) for i in range(3)], -1) * more[..., None]
    return beyond, lambda u, t: unit(out(u, t))


def both(sides, side):
    """The surface of one side that goes on into the other one behind the middle of the back."""
    def join(i): return lambda u, t: np.where((np.asarray(u) <= 1)[..., None], sides[side][i](u, t), sides[-side][i](2 - np.asarray(u), t))
    return join(0), join(1)


class Pile:
    """Collects pieces of hair the way finish.py wants them."""
    def __init__(self): self.P, self.F, self.UV, self.N, self.C = [], [], [], [], []; self.n = 0
    def add(self, P, F, UV, C, out):
        P = np.asarray(P); N = np.zeros_like(P); T = np.array([[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1)]); fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        for k in range(3): np.add.at(N, T[:, k], fn)
        if (N * out).sum() < 0: N, F = -N, [f[::-1] for f in F]
        self.P.append(P); self.N.append(unit(N)); self.UV.append(UV); self.C.append(C); self.F += [[i + self.n for i in f] for f in F]; self.n += len(P)
    def done(self): return np.concatenate(self.P), self.F, np.concatenate(self.UV), np.concatenate(self.N), np.clip(np.concatenate(self.C), 0, 1)


def lock(pile, place, out, u0, u1, t0, t1, thick, tint, steps=13, across=5, raise_=0.0, tip=0.0, flick=0.0, lean=0.0, column=0, end=(0.86, 0.98, 1.0, 0.96, 0.82, 0.42)):
    """One lock on the surface, from u0 to u1 and t0 to t1: round on the outside, open where nobody sees it, and closed to a point at its end.
    tip: where the point lies across the lock (-1 to 1). flick: how far the point turns outward, in meters. lean: how far the lock drifts sideways on its way."""
    q = np.linspace(0, 1, steps + 1) ** 1.12; rows = []; mid = (u0 + u1) / 2; half = (u1 - u0) / 2; v = np.linspace(-1, 1, across + 1)
    for a in q:
        narrow = np.interp(a, [0, 0.12, 0.6, 0.82, 0.93, 1], end); c = mid + half * tip * smooth(0.55, 1, a) + lean * a; uu = c + half * narrow * v; tt = np.full_like(uu, t0 + (t1 - t0) * a) - 0.012 * v ** 2; fat = thick * np.interp(a, [0, 0.15, 0.7, 0.92, 1], [0.35, 0.85, 1.0, 0.6, 0.05]); rows.append(place(uu, tt) + out(uu, tt) * (raise_ * np.sin(np.pi * min(a * 0.9 + 0.1, 1)) + fat * np.sqrt(np.clip(1 - np.abs(v) ** 2.4, 0, 1)) - 0.35 * thick * np.abs(v) ** 3 + flick * smooth(0.6, 1, a) ** 1.5)[:, None])
    P = np.array(rows).reshape(-1, 3); m = across + 1; F = [[a * m + j, a * m + j + 1, (a + 1) * m + j + 1, (a + 1) * m + j] for a in range(steps) for j in range(across)]; UV = np.array([[(COLS - 1 + 0.06 + 0.88 * (j / across if column % 2 else 1 - j / across)) / COLS, 1 - (0.04 + 0.92 * a)] for a in q for j in range(m)])
    groove = 1 - 0.72 * np.abs(v) ** 3; C = np.array([[groove[j] * (0.80 + 0.20 * smooth(0, 0.35, a)), tint, a] for a in q for j in range(m)]); pile.add(P, F, UV, C, np.repeat(np.array([out(np.full(1, mid), np.full(1, t0 + (t1 - t0) * a))[0] for a in q]), m, 0))


def sheet(pile, place, out, s, n=22, m=14, sink=0.004):
    """The closed layer below the locks. It ends a little before they do."""
    u, t = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, s.get("layer", 0.99), m + 1), indexing="ij"); N = out(u.ravel(), t.ravel()); P = place(u.ravel(), t.ravel()) - N * sink; w = m + 1; F = [[a * w + j, a * w + j + 1, (a + 1) * w + j + 1, (a + 1) * w + j] for a in range(n) for j in range(m)]
    UV = np.stack([(COLS - 1 + 0.1 + 0.8 * np.abs((u.ravel() * 6) % 2 - 1)) / COLS, 1 - t.ravel()], -1); pile.add(P, F, UV, np.stack([np.full(len(P), 0.42), np.full(len(P), 0.40), t.ravel()], -1), N)


def grow(h, ref, s, seed=1, over=None):
    """The whole head of hair. s: the "hair" part of a person's file."""
    if s.get("caps"): return sculpt(h, ref, s, seed, over)
    if s["style"] in COMBED: return comb(h, ref, s, seed, over)
    g = np.random.default_rng(seed + 100); head = Head(h, ref, Skull(h, ref, 0.012, over)); pile = Pile(); k = head.k; wide = s.get("locks", 9)
    sides = {side: surface(head, s, side) for side in (1, -1)}
    if s.get("smooth"):
        for side in (1, -1): shell(pile, *sides[side], s, k, g); place, out = both(sides, side); [lock(pile, place, out, a, b, t0, t1, 0.0050 * k, 0.55, across=5, raise_=0.004 * k, flick=flick / 1000 * k, lean=lean) for a, b, t0, t1, flick, lean in s.get("loose", {}).get("left" if side > 0 else "right", [])]
        return pile.done()
    for side in (1, -1):
        place, out = both(sides, side); sheet(pile, place, out, s, sink=0.0035 * k)
        # The lower locks lie side by side. Wider at the front, where they are looked at.
        edge = np.linspace(0, 1, wide + 1) ** 1.12; edge[1:-1] += g.normal(0, 0.020, wide - 1)
        for j, (a, b) in enumerate(zip(edge, edge[1:])): lock(pile, place, out, a - 0.012 * (j > 0), b + 0.016, 0.0, 1.015 + g.uniform(-0.015, 0.02), g.uniform(0.0065, 0.0105) * k, 0.5 + g.normal(0, 0.03), tip=g.uniform(-0.35, 0.35), flick=g.uniform(-0.002, 0.003) * k, column=j)
        # A few more lie over their seams, so that the pattern is not a fence.
        for j in range(s.get("upper", 5)):
            c = edge[1 + j * (wide - 1) // s.get("upper", 5)] + g.normal(0, 0.004); w = g.uniform(0.85, 1.1) * (0.030 + 0.045 * c); lock(pile, place, out, c - w, c + w, g.uniform(0.0, 0.04), g.uniform(0.90, 1.03), 0.0075 * k, 0.53 + g.normal(0, 0.05), raise_=0.0085 * k, tip=g.uniform(-0.6, 0.6), lean=g.normal(0, 0.012), column=j + 1, end=(0.5, 0.8, 1.0, 0.80, 0.50, 0.05))
        for a, b, t0, t1, flick, lean in s.get("loose", {}).get("left" if side > 0 else "right", []): lock(pile, place, out, a, b, t0, t1, 0.0050 * k, 0.55, across=4, raise_=0.006 * k, flick=flick / 1000 * k, lean=lean)
    return pile.done()


def shell(pile, place, out, s, k, g, n=60, m=22):
    """One side of smooth hair: a single round surface with shallow grooves where locks part, a soft valley at the parting, and an edge that turns in."""
    cuts = np.sort(np.concatenate([[0], np.linspace(0, 1, s.get("locks", 8) + 1)[1:-1] + g.normal(0, 0.018, s.get("locks", 8) - 1), [1]])); u = np.linspace(0, 1, n + 1); i = np.clip(np.searchsorted(cuts, u, side="right") - 1, 0, len(cuts) - 2); w = (u - cuts[i]) / (cuts[i + 1] - cuts[i]); w[-1] = 0.5; w[0] = 0.35; ridge = np.sqrt(np.clip(1 - np.abs(2 * w - 1) ** 3, 0, 1)); long = 1 + (g.uniform(-0.012, 0.016, len(cuts) - 1)[i]) + s.get("scallop", 0.016) * (ridge - 0.6)
    for _ in range(4): long[1:-1] = 0.5 * long[1:-1] + 0.25 * (long[2:] + long[:-2])      # no steps along the lower edge
    q = np.linspace(0, 1, m + 1) ** 0.95; rows = []; C = []; fat = s.get("ridge_mm", 3.2) / 1000 * k
    for a in q: t = a * long; grow_ = fat * (ridge - 0.5) * smooth(0.10, 0.75, a); rows.append(place(u, t) + out(u, t) * (grow_ - 0.0035 * k * smooth(0.05, 0.0, a) * smooth(1.02, 0.80, u))[:, None]); C.append(np.stack([(0.80 + 0.20 * ridge) * (0.82 + 0.18 * smooth(0, 0.12, a)), np.full(n + 1, 0.52) + 0.03 * np.sin(17 * cuts[i]), np.full(n + 1, a)], -1))
    end, o = rows[-1], out(u, long)      # the edge is as thick as a finger, and dark inside
    for deep, up, dark, t in ((0.0030, -0.0018, 0.85, 1), (0.0075, 0.001, 0.5, 1), (0.0095, 0, 0.32, 0.92), (0.0095, 0, 0.26, 0.55)): rows.append(place(u, t * long) - out(u, t * long) * deep * k + UP * up * k); C.append(np.stack([np.full(n + 1, dark), np.full(n + 1, 0.45), np.ones(n + 1)], -1))
    P = np.array(rows); C = np.array(C); r = len(rows)
    # The edge beside the face is as thick as the one below.
    side = np.array([place(u[:1], np.full(1, min(a / m, 1.0)) * long[0])[0] - out(u[:1], np.full(1, min(a / m, 1.0)) * long[0])[0] * 0.010 * k * smooth(0, 3, a) for a in range(r)]) + (P[:, 1] - P[:, 0]) * 0.4; P = np.concatenate([side[:, None], P], 1); C = np.concatenate([C[:, :1] * [0.45, 1, 1], C], 1); u = np.concatenate([[0], u]); long = np.concatenate([long[:1], long]); n += 1; w_ = n + 1; F = [[a * w_ + j, a * w_ + j + 1, (a + 1) * w_ + j + 1, (a + 1) * w_ + j] for a in range(r - 1) for j in range(n)]; UV = np.array([[(COLS - 1 + 0.08 + 0.84 * abs((x * 7) % 2 - 1)) / COLS, 1 - (0.04 + 0.92 * min(a / m, 1))] for a in range(r) for x in u]); O = np.concatenate([np.repeat(out(u, q[a if a <= m else m] * long)[None], 1, 0) for a in range(r)])
    pile.add(P.reshape(-1, 3), F, UV, np.concatenate(C), np.where((np.arange(r) <= m)[:, None, None], O, 0).reshape(-1, 3))


# ------------------------------------------------ shorter hair, combed over the skull

"""Short and layered cuts have no single surface. Here every lock starts somewhere on the scalp and follows the skull the way the hair is combed, until it
has its length or reaches the line where the cut ends. Lengths are in millimeters on a head of plain size. All tables go around the head, from the middle
of the forehead (0 degrees) over the ear (about 90) to the nape (180).
    volume      how far the hair stands off the skull, by height above the eyes
    ends        how high above the eyes the locks end, around the head
    rings       rows of locks from the lowest to the uppermost: how far up they start (1 hairline, 0 crown), how many, how long
"""
AROUND = [0, 30, 60, 85, 110, 145, 180]
COMBED = {
    "crop": {"crown": (0.02, 0.045, 1), "volume": [(-70, 2), (0, 3), (45, 4.5), (80, 9), (120, 11)], "ends": [70, 58, 20, 6, -14, -44, -48], "rings": [(1.0, 30, 22), (0.84, 28, 26), (0.66, 24, 32), (0.48, 20, 36), (0.30, 14, 38), (0.12, 8, 36)], "thick": 4.0, "flick": 2.0, "wide": 0.80},
    "layers": {"crown": (0.03, 0.03, 1), "volume": [(-90, 7), (-30, 11), (30, 14), (80, 13), (120, 12)], "ends": [30, 18, -22, -46, -62, -84, -88], "rings": [(0.98, 22, 70), (0.74, 18, 105), (0.50, 14, 130), (0.28, 11, 150), (0.08, 8, 165)], "thick": 6.5, "flick": 5.0, "wide": 0.78},
    "tousle": {"crown": (0.0, 0.03, 1), "volume": [(-70, 8), (-20, 12), (30, 17), (80, 18), (120, 17)], "ends": [27, 22, -4, -18, -36, -62, -66], "rings": [(0.98, 24, 50), (0.76, 20, 66), (0.54, 16, 76), (0.34, 12, 84), (0.14, 8, 90)], "thick": 7.0, "flick": 7.0, "wide": 0.80},
}


def way(style, s, d, side):
    """Which way the hair is combed at a direction d from the middle of the head."""
    x, y, z = d.T; top = smooth(0.35, 0.85, z); front = smooth(0.1, -0.6, y); part = s.get("part", 0.18); c = unit(np.array(s["crown"])); from_crown = unit(d - c * (d @ c)[:, None]); down = np.array([0, 0, -1.0]) + 0 * d; ahead = np.array([0, -1.0, 0]) + 0 * d; across = np.stack([np.sign(x - part) + (x == part), 0 * x, 0 * x], -1)
    if style == "crop": return down * (1 - top)[:, None] + np.array([0, 0.45, 0]) * ((1 - top) * smooth(0.5, -0.2, y))[:, None] + (ahead * 0.9 + np.array([s.get("sweep", 0.55), 0, 0])) * top[:, None]
    if style == "layers": return down * (0.55 + 0.6 * (1 - top))[:, None] + across * (0.35 + 0.85 * top * (0.4 + 0.6 * front))[:, None] + ahead * (0.45 * front * top)[:, None] + from_crown * 0.5 + np.array([0, 0.35, 0]) * (smooth(0.35, -0.1, z) * smooth(0.3, -0.5, y))[:, None]
    return from_crown + down * 0.45 + ahead * (0.35 * front)[:, None] + np.array([s.get("sweep", 0.25), 0, 0]) * (front * top)[:, None]


def tress(pile, head, D, wide, lift, thick, tint, across=5, column=0, end=(0.62, 0.95, 1.0, 0.86, 0.58, 0.04), tip=0.0, twist=0.0):
    """One lock along the directions D (rows, 3). wide: half its width in meters, lift: how far each row stands off the skull."""
    n = len(D); a = np.linspace(0, 1, n); r = head.at(D); C = head.mid + D * r[:, None]; T = unit(np.gradient(C, axis=0)); L = unit(np.cross(D, T)); v = np.linspace(-1, 1, across + 1); w = wide * np.interp(a, [0, 0.12, 0.45, 0.70, 0.88, 1], end); fat = thick * np.interp(a, [0, 0.15, 0.65, 0.9, 1], [0.3, 0.85, 1.0, 0.65, 0.05])
    off = w[:, None] * v + (tip * wide * smooth(0.45, 1, a))[:, None]; Q = C[:, None] + L[:, None] * off[..., None]; q = unit(Q - head.mid); up = lift[:, None] + fat[:, None] * np.sqrt(np.clip(1 - np.abs(v) ** 2.4, 0, 1)) - 0.30 * thick * np.abs(v) ** 3 + twist * thick * v * np.sin(np.pi * a)[:, None]
    P = head.mid + q * (head.at(q) + up)[..., None]; m = across + 1; F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n - 1) for j in range(across)]
    UV = np.array([[(COLS - 1 + 0.06 + 0.88 * (j / across if column % 2 else 1 - j / across)) / COLS, 1 - (0.04 + 0.92 * b)] for b in a for j in range(m)]); groove = 1 - 0.72 * np.abs(v) ** 3; col = np.array([[groove[j] * (0.78 + 0.22 * smooth(0, 0.35, b)), tint, b] for b in a for j in range(m)]); pile.add(P.reshape(-1, 3), F, UV, col, q.reshape(-1, 3))


def comb(h, ref, s, seed, over):
    """A whole head of combed hair."""
    s = {**COMBED[s["style"]], **s}; style = s["style"]; g = np.random.default_rng(seed + s.get("seed", 100)); skull = Skull(h, ref, 0.012, over); head = Head(h, ref, skull); pile = Pile(); k = head.k / 1000; line = s.get("hairline", {}); high = lambda P: (P[..., 2] - head.eye[2]) / k
    vol = lambda P: np.interp(high(P), *zip(*s["volume"])) * s.get("full", 1.0); turn = lambda d: np.degrees(np.arctan2(np.abs(d[..., 0]), -d[..., 1])); ends = lambda d: np.interp(turn(d), AROUND, s["ends"]) + (s.get("slant", 0) * d[..., 0])
    # The hairline as an angle from the top, for every way around the head.
    many = 73; phi = np.linspace(-np.pi, np.pi, many); th = np.linspace(0.05, 2.5, 90); PH, TH = np.meshgrid(phi, th, indexing="ij"); ray = lambda p, t: np.stack([np.sin(t) * np.sin(p), -np.sin(t) * np.cos(p), np.cos(t)], -1); d = ray(PH, TH); on = head.mid + d * head.at(d)[..., None]; plain = skull.at(on.reshape(-1, 3))[2]; e = hairline(plain, line).reshape(PH.shape)
    edge = np.array([th[np.argmax(r < 0.002)] if (r < 0.002).any() else th[-1] for r in e]); edge[-1] = edge[0]
    for _ in range(3): edge = 0.5 * edge + 0.25 * (np.roll(edge[:-1], 1)[np.arange(many) % (many - 1)] + np.roll(edge[:-1], -1)[np.arange(many) % (many - 1)])
    limit = lambda p: np.interp((p + np.pi) % (2 * np.pi) - np.pi, phi, edge)
    # The closed layer below: the whole scalp, thick in the middle and thin at the hairline.
    rows = 16; q = np.linspace(0, 1, rows); PH, Q = np.meshgrid(phi, q, indexing="ij"); d = ray(PH, 0.02 + Q * (edge[:, None] - 0.02)); P = head.mid + d * head.at(d)[..., None]; P = P + d * (k * vol(P) * 0.80 * smooth(1.0, 0.72, Q) + 0.0007)[..., None]; F = [[i * rows + j, i * rows + j + 1, (i + 1) * rows + j + 1, (i + 1) * rows + j] for i in range(many - 1) for j in range(rows - 1)]
    UV = np.stack([(COLS - 1 + 0.1 + 0.8 * np.abs((np.linspace(0, 14, many)[:, None] + 0 * Q) % 2 - 1)) / COLS, 1 - Q], -1); pile.add(P.reshape(-1, 3), F, UV.reshape(-1, 2), np.stack([np.full(P.size // 3, 0.44), np.full(P.size // 3, 0.42), Q.ravel()], -1), d.reshape(-1, 3))
    def path(d, long, low, steps=60):
        """Follows the comb from d. Returns directions, evenly spaced, or nothing when there is no room for a lock."""
        out = [d]; step = long * k / steps
        for _ in range(steps):
            r = head.at(d[None])[0]; t = way(style, s, d[None], 0)[0]; t = t - d * (t @ d); d = unit(d * r + unit(t) * step); out.append(d)
            if high(head.mid + d * r) < low + ends(d): break
        o = np.array(out); return o[np.linspace(0, len(o) - 1, 13).round().astype(int)] if len(o) > 12 else None
    def put(p, share, long, wide, level, jitter=1.0, stand=0.0):
        d = ray(np.array(p), np.array(max(0.03, share * limit(p)))); D = path(d, long, g.normal(0, 5) * jitter)
        if D is None: return
        a = np.linspace(0, 1, len(D)); at = head.mid + D * head.at(D)[:, None]; root = smooth(0.0, 0.30, a) if share > 0.9 else 0.75 + 0.25 * smooth(0, 0.3, a)
        lift = k * (vol(at) * root * (1 - 0.35 * smooth(0.65, 1, a)) + level + g.uniform(-0.5, 1.0) * jitter + s["flick"] * g.uniform(0.1, 1.2) * smooth(0.55, 1, a) ** 1.5 + stand * smooth(0.0, 1.0, a) ** 1.3)
        tress(pile, head, D, wide, lift, s["thick"] * k * g.uniform(0.85, 1.15), 0.51 + g.normal(0, 0.035), column=int(g.integers(2)), tip=g.uniform(-0.6, 0.6), twist=g.uniform(-0.25, 0.25))
    for i, (share, n, long) in enumerate(s["rings"]):
        for j in range(n):
            p = (j + 0.5 * (i % 2) + g.normal(0, 0.13)) / n * 2 * np.pi - np.pi; t = share * limit(p); wide = np.pi * max(np.sin(t), 0.25) * 0.10 * head.k / n * s["wide"] * 1.25; put(p, share + g.normal(0, 0.025) * (share < 0.95), long * g.uniform(0.88, 1.12), wide, i * 0.9)
    for p, share, long, wide, level, stand in s.get("extra", []): put(np.radians(p), share, long, wide * k, level, 0.3, stand)      # single locks: a tuft, a fringe, by hand
    return pile.done()


# ------------------------------------------------ short hair, sculpted

"""Short hair as a sculptor would make it: a few round caps, one over the other. Each cap runs from the crown to its own edge, has soft grooves where locks part,
and ends in points. Around the head goes from -180 to 180 degrees: 0 is the middle of the forehead, 90 the left ear.
    ends        [degrees, mm above the eyes]: where the cap ends
    lean        [degrees, degrees]: how far the locks that start there are combed around the head on their way down
    thick       [degrees, mm]: how far the cap stands off the skull at its fullest. rim_mm: at its edge
    locks       how many. points_mm: how much longer their middle is. groove_mm: how deep the grooves between them are
    lift        [degrees, wide, share of the way down, wide, mm]: a place that stands up more, such as a fringe or a quiff
"""


def round_(table, x):
    """A smooth table around the head."""
    from scipy.interpolate import PchipInterpolator
    t = np.array(sorted(map(tuple, table)), float)
    if t[0, 0] >= 0: t = np.concatenate([t[t[:, 0] > 0][::-1] * [-1, 1], t])      # both sides alike
    t = np.concatenate([t[-3:-1] - [360, 0], t, t[1:3] + [360, 0]]) if t[-1, 0] == 180 and t[0, 0] == -180 else np.concatenate([t - [360, 0], t, t + [360, 0]]); t = t[np.unique(t[:, 0], return_index=True)[1]]
    return PchipInterpolator(t[:, 0], t[:, 1])(x)


def cap(pile, head, s, c, g, column):
    k = head.k / 1000; many = c["locks"]; fine = c.get("fine", 9); rows = c.get("rows", 20); pole = unit(np.array(s.get("crown", [0.02, 0.35, 1.0]))); side = unit(np.cross([0, -1.0, 0], pole)); ahead = np.cross(pole, side)
    if ahead[1] > 0: side, ahead = -side, -ahead
    if side[0] < 0: side = -side
    ray = lambda p, t: np.cos(t)[..., None] * pole + np.sin(t)[..., None] * (np.cos(p)[..., None] * ahead + np.sin(p)[..., None] * side)
    size = 1 + g.uniform(-c.get("uneven", 0.35), c.get("uneven", 0.35), many); cuts = np.concatenate([[0], np.cumsum(size / size.sum())]); w = np.linspace(0, 1, fine + 1); u = np.concatenate([a + (b - a) * w[:-1] for a, b in zip(cuts, cuts[1:])] + [[1.0]]); lock = np.minimum(np.repeat(np.arange(many + 1), fine)[: len(u)], many - 1); w = np.concatenate([np.tile(w[:-1], many), [0.0]]); lock[-1] = 0
    phi = u * 360 - 180; lean = round_(c.get("lean", [[0, 0], [180, 0]]), phi) + g.normal(0, c.get("stray", 2), many)[lock] * np.sin(np.pi * w) ** 0.5; b = np.abs(2 * w - 1); ridge = np.sqrt(np.clip(1 - b ** 2.6, 0, 1)); point = (1 - b ** 1.5); grow_ = g.uniform(0, 1, many)[lock]; tint = g.normal(0, 0.03, many)[lock]
    # How far down each lock goes: until its height is below the edge.
    th = np.linspace(0.05, 2.75, 140); last = np.radians(phi + lean); D = ray(last[:, None] + 0 * th, th[None] + 0 * last[:, None]); around = np.degrees(np.arctan2(D[..., 0], -D[..., 1])); r = head.at(D); high = (head.mid[2] + D[..., 2] * r - head.eye[2]) / k; below = high < round_(c["ends"], around) - c.get("points_mm", 8) * point[:, None] * (0.6 + 0.8 * grow_[:, None]) + 0.35 * c.get("points_mm", 8)
    stop = th[np.where(below.any(1), below.argmax(1), len(th) - 1)]
    stop = np.minimum(stop, (0.5 * stop + 0.25 * np.roll(stop, 1) + 0.25 * np.roll(stop, -1))); q = np.linspace(0, 1, rows + 1) ** 0.85; bend = q ** 1.25; p = np.radians(phi[:, None] + lean[:, None] * bend); t = 0.012 + (stop[:, None] - 0.012) * q; D = ray(p, t); r = head.at(D); turn = np.degrees(np.arctan2(D[..., 0], -D[..., 1]))
    full = round_(c["thick"], turn) if isinstance(c["thick"], list) else np.full(turn.shape, float(c["thick"])); rim = c.get("rim_mm", 2.5); up = full * smooth(1.0, 0.62, q) + rim * (1 - smooth(1.0, 0.62, q)); wrap = lambda a: (a + 180) % 360 - 180
    for at, wide, down, tall, mm in c.get("lift", []): up = up + mm * np.exp(-(wrap(turn - at) / wide) ** 2) * np.exp(-((q - down) / tall) ** 2)
    up = up + c.get("groove_mm", 4) * (ridge[:, None] - 0.75) * smooth(0.06, 0.55, q) + c.get("groove_mm", 4) * 0.5 * (grow_[:, None] - 0.5) * ridge[:, None] * smooth(0.2, 0.7, q); up = up + c.get("flick_mm", 0) * smooth(0.72, 1, q) ** 1.5 * (0.3 + grow_[:, None]) * point[:, None]
    P = [head.mid + D[:, j] * (r[:, j] + np.maximum(up[:, j], 1.0) * k)[:, None] for j in range(rows + 1)]; C = [np.stack([(0.62 + 0.38 * ridge) * (0.80 + 0.20 * smooth(0, 0.3, a)), 0.52 + tint, np.full(len(u), a)], -1) for a in q]
    for deep, back, dark in ((0.6, 0.003, 0.72), (1.0, 0.02, 0.42), (1.0, 0.16, 0.26)): d = ray(p[:, -1], t[:, -1] * (1 - back)); e = np.maximum(up[:, -1], 1.0) * (1 - 0.8 * deep) * k; P.append(head.mid + d * (head.at(d) + e)[:, None]); C.append(np.stack([np.full(len(u), dark), 0.45 + 0 * u, 1 + 0 * u], -1))
    P, C = np.array(P), np.array(C); n = len(u); m = len(P); F = [[a * n + j, a * n + j + 1, (a + 1) * n + j + 1, (a + 1) * n + j] for a in range(m - 1) for j in range(n - 1)]; UV = np.array([[(COLS - 1 + 0.08 + 0.84 * abs((x * many / 2) % 2 - 1)) / COLS, 1 - (0.04 + 0.92 * min(a / rows, 1))] for a in range(m) for x in u]); O = np.concatenate([D.transpose(1, 0, 2), np.zeros((m - rows - 1, n, 3))])
    pile.add(P.reshape(-1, 3), F, UV, C.reshape(-1, 3), O.reshape(-1, 3))


def sculpt(h, ref, s, seed, over):
    g = np.random.default_rng(seed + s.get("seed", 100)); skull = Skull(h, ref, 0.012, over); head = Head(h, ref, skull); pile = Pile()
    for i, c in enumerate(s["caps"]): cap(pile, head, s, c, g, i)
    k = head.k / 1000
    for at, high, long, wide, mm, sweep in s.get("tufts", []):      # single locks that stand up: where they start, how long and wide they are, how far their tip stands off, which way they go
        a, e = np.radians(at), np.radians(high); d = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)]); b = np.radians(sweep); x = unit(np.cross(UP, d)); y = np.cross(d, x); go = np.cos(b) * -y + np.sin(b) * x; across = unit(np.cross(d, go)); base = s["caps"][-1]["thick"]; base = round_(base, np.array([at]))[0] if isinstance(base, list) else base
        q = np.linspace(0, 1, 10); C = head.mid + d * (head.at(d[None])[0] + (base - 9) * k) + (go * (long * q ** 1.5)[:, None] + d * ((mm + 9) * np.sin(q * 1.75) / np.sin(1.57))[:, None]) * k; T = unit(np.gradient(C, axis=0)); N = unit(np.cross(across, T)); size = wide * k * np.interp(q, [0, 0.3, 0.7, 1], [1, 1, 0.62, 0.03]); ring = np.linspace(0, 2 * np.pi, 11)
        off = across[None, None] * np.cos(ring)[None, :, None] + N[:, None] * (0.42 * np.sin(ring))[None, :, None]; P = C[:, None] + off * size[:, None, None]; n = len(ring); F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(q) - 1) for j in range(n - 1)]
        c = np.cross(P[1, 1] - P[0, 1], P[0, 2] - P[0, 1]); F = F if c @ off[0, 1] < 0 else [f[::-1] for f in F]; UV = np.array([[(COLS - 1 + 0.08 + 0.84 * abs((j / 5) % 2 - 1)) / COLS, 1 - (0.04 + 0.92 * v)] for v in q for j in range(n)]); pile.add(P.reshape(-1, 3), F, UV, np.array([[0.62 + 0.3 * v, 0.53, v] for v in q for _ in range(n)]), unit(off.reshape(-1, 3)))
    return pile.done()
