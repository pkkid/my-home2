"""Clothes: cut from patterns, tied to the body, trimmed with collars, cuffs, and hems, and painted. Only numpy, no Blender.

The patterns are pieces from MakeHuman (CC0), of which only the shape and the layout of the pieces are used. Everything on them, the cloth
and its folds, seams, pockets, and laces, is made here.
"""
import numpy as np
from scipy.spatial import cKDTree
from human import PACKS
from rig import IX, arms as on_arm
from skin import noise, smooth

SUITS = PACKS / "makehuman_system_assets/clothes"; UP = np.array([0, 0, 1.0])
CUTS = {"long": "male_casualsuit02", "short": "male_casualsuit04", "short-f": "female_casualsuit01", "jeans": "male_casualsuit02"}
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
ids = lambda f: [int(i) for i in f if i >= 0]


def parts(n, F):
    """Which piece each face belongs to, when nothing connects them."""
    p = list(range(n))
    def top(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for q in F:
        for a in q[1:]: p[top(a)] = top(q[0])
    return np.array([top(q[0]) for q in F])


def piece(h, folder, pick):
    """One piece of a set: points, quads, texture coordinates for each corner, and the body points that carry it."""
    P, F, VT, FT, idx, w = h.wear(folder); c = parts(len(P), F); keep = np.flatnonzero(pick(P, F, c)); used = np.unique([i for j in keep for i in F[j]]); new = {i: k for k, i in enumerate(used)}
    pad = lambda q, x: list(q) + [x] * (4 - len(q))
    return P[used], np.array([pad([new[i] for i in F[j]], -1) for j in keep]), np.array([pad([VT[i].tolist() for i in FT[j]], [0, 0]) for j in keep]), idx[used], w[used]


def high(P, F, c): tops = {u: P[[i for j in np.flatnonzero(c == u) for i in F[j]], 2].max() for u in np.unique(c)}; return c == max(tops, key=tops.get)
def low(P, F, c): tops = {u: P[[i for j in np.flatnonzero(c == u) for i in F[j]], 2].max() for u in np.unique(c)}; return c == min(tops, key=tops.get)


def loops(F):
    """The open edges, each as a ring of points."""
    e = {}
    for f in F:
        f = ids(f)
        for a, b in zip(f, f[1:] + f[:1]): k = (min(a, b), max(a, b)); e[k] = e.get(k, 0) + 1
    nb = {}
    for (a, c), n in e.items():
        if n == 1: nb.setdefault(a, []).append(c); nb.setdefault(c, []).append(a)
    out, left = [], set(nb)
    while left:
        L = [min(left)]; left.discard(L[0])
        while q := [i for i in nb[L[-1]] if i in left]: left.discard(q[0]); L.append(q[0])
        out.append(L)
    return out


def normals(P, F):
    N = np.zeros((len(P), 3)); sizes = {}
    for f in F: f = ids(f); sizes.setdefault(len(f), []).append(f)
    for n, f in sizes.items():
        f = np.array(f); c = np.cross(P[f[:, 2]] - P[f[:, 0]], P[f[:, -1]] - P[f[:, 1]])
        for j in range(n): np.add.at(N, f[:, j], c)
    return unit(N)


class Limb:
    """How thick the body is around an axis. Read as a smooth curve, so that bands around it are smooth too."""
    def __init__(self, V, a, b, front): self.V, self.a, self.y = V, a, unit(b - a); self.x = unit(np.cross(self.y, front)); self.z = np.cross(self.x, self.y)
    def split(self, p): q = p - self.a; x, z = q @ self.x, q @ self.z; return q @ self.y, np.arctan2(x, z), np.hypot(x, z)
    def curve(self, s, thick=0.012, reach=0.3, order=2):
        t, ang, r = self.split(self.V); m = (abs(t - s) < thick) & (r < reach); B = lambda a: np.stack([np.ones_like(a)] + [f(k * a) for k in range(1, order + 1) for f in (np.cos, np.sin)], -1); c = np.linalg.lstsq(B(ang[m]), r[m], rcond=None)[0]; return lambda a: B(a) @ c
    def point(self, s, ang, r): s, ang, r = np.broadcast_arrays(s, ang, r); return self.a + s[..., None] * self.y + (r * np.sin(ang))[..., None] * self.x + (r * np.cos(ang))[..., None] * self.z


def limbs(h, M):
    J = lambda b: M[IX[b], :3, 3]; a = on_arm(h.body); A, V, out = h.V[h.body[a > 0.4]], h.V[h.body[a < 0.4]], {}      # hands hang beside the hips, so both are measured apart
    for s in "lr": k = 1 if s == "l" else -1; side = V[V[:, 0] * k > 0]; out["arm_" + s] = Limb(A[A[:, 0] * k > 0], J("hand_" + s), J("fore_" + s), UP); out["leg_" + s] = Limb(side[side[:, 2] < J("thigh_l")[2]], J("foot_" + s), J("shin_" + s), np.array([0, -1.0, 0]))
    trunk = V[abs(V[:, 0]) < abs(J("thigh_l")[0]) * 1.9]; c = J("hips") * [0, 1, 1]; out["trunk"] = Limb(trunk, c, c + UP, np.array([0, -1.0, 0])); return out


def steps_from(F, ring, n):
    """How many faces each point is away from an open edge."""
    d = np.full(n, 99); d[ring] = 0
    for i in range(12):
        for f in F:
            f = ids(f); m = d[f].min() + 1; d[f] = np.minimum(d[f], np.where(d[f] <= m, d[f], m) if m < 99 else d[f])
    return d


def even(t, d, stop, rows=6):
    """Lets the last rows before an edge run straight around the limb."""
    base = np.array([t[d == i].mean() for i in range(rows + 1)]); want = stop + (base[rows] - stop) * np.arange(rows + 1) / rows; k = np.clip(d, 0, rows); w = np.where(d <= rows, 1 - k / rows, 0) ** 0.7; return t * (1 - w) + want[k] * w


def cut(h, M, spec):
    """All pieces, ready to be hung on the body."""
    L = limbs(h, M); out = {"pieces": ["bottom", "top"]}; bf = [f for f, g in zip(h.faces, h.groups) if g == "body"]; u = np.unique(np.concatenate(bf)); new = np.zeros(20000, int); new[u] = np.arange(len(u)); k = h.scale / 0.1; bf = [f for f in bf if h.V[f, 2].min() > 0.085 * k]        # no feet, which the trousers would fall on
    armed = on_arm(slice(None)); F4 = lambda faces: np.array([[new[i] for i in f] + [-1] * (4 - len(f)) for f in faces]); out["body.P"], out["body.F"], out["arms.F"] = h.V[u], F4([f for f in bf if armed[f].max() < 0.5]), F4([f for f in bf if armed[f].max() >= 0.5]); hip = M[IX["hips"], 2, 3]
    for name in ("bottom", "top"):
        c = spec["clothes"][name]; P, F, UV, idx, w = piece(h, SUITS / CUTS[c["cut"]], high if name == "top" else low); P = P + normals(P, F) * c["loose_mm"] / 1000; R = loops(F); pin = np.zeros(len(P)); by = sorted(R, key=lambda l: P[l, 2].mean()); extra = {}; sleeve = (armed[idx] * w).sum(1)
        if name == "top":
            neck = by[-1]; hem = min(R, key=lambda l: abs(P[l, 0].mean()) + P[l, 2].mean()); pin[neck] = 1; arms = [l for l in R if l is not neck and l is not hem]; extra = {"neck": neck, "hem": hem}
            old, wish = P[hem, 2].mean(), hip + c.get("hem_mm", -60) / 1000; pit = P[hem, 2].mean() + 0.6 * (P[neck, 2].mean() - old); t = np.clip((pit - P[:, 2]) / (pit - old), 0, 1); t *= smooth(0.45, 0.2, sleeve); P[:, 2] += (wish - old) * t
            # The body of the piece loses some of its width toward the hem.
            f = c.get("taper", 0.0) * t ** 1.5; mid = L["trunk"].a; far = L["trunk"].split(P)[2]; P[:, 0] -= P[:, 0] * f; P[:, 1] -= (P[:, 1] - mid[1]) * f
            if c.get("trim") == "rib":
                s, a, r = L["trunk"].split(P[hem]); s = np.full(len(hem), wish - hip); P[hem] = L["trunk"].point(s, a, np.max([L["trunk"].curve(wish - hip - c.get("band_mm", 55) / 1000 * k * f_, 0.02, order=4)(a) for f_ in (0, 0.5, 1)], 0) + 0.015); pin[hem] = 1
            d = steps_from(F, neck, len(P)); way = np.zeros_like(P); way[neck] = inward(P, F, neck); from_ = cKDTree(P[neck]).query(P)[1]; P += way[neck][from_] * (c.get("neck_mm", 8) / 1000 * np.clip(1 - d / 4, 0, 1))[:, None]        # how open the collar is
            for l in arms:
                side = "l" if P[l, 0].mean() > 0 else "r"; extra["cuff_" + side] = l
                if c["cut"] == "long": A = L["arm_" + side]; s, a, r = A.split(P[l]); d = steps_from(F, l, len(P)); near = (d <= 10) & (sleeve > 0.5) & (np.sign(P[:, 0]) == (1 if side == "l" else -1)); t_, a_, r_ = A.split(P); end = c.get("sleeve_mm", 50) / 1000 * k; t_ = even(np.where(near, t_, 0), np.where(near, d, 99), end, 10); P[near] = A.point(t_[near], a_[near], r_[near]); s = np.full(len(l), end); P[l] = A.point(s, a, A.curve(end)(a) + 0.0055); pin[l] = 1
        else:
            pin[by[-1]] = 1; extra = {"waist": by[-1]}
            for l in by[:-1]: extra["leg_l" if P[l, 0].mean() > 0 else "leg_r"] = l
            for s in "lr":
                A = L["leg_" + s]; q = P[:, 0] * (1 if s == "l" else -1) > 0; high_ = np.linalg.norm(M[IX["thigh_" + s], :3, 3] - A.a); t, a, r = A.split(P); knee = np.linalg.norm(M[IX["shin_" + s], :3, 3] - A.a); end = t[extra["leg_" + s]].mean(); stop = c.get("end_mm", -12) / 1000 * k
                turn = 0.72 * high_ if c.get("short") else knee; stop = knee * c["short"] if c.get("short") else stop; turn = max(turn, stop + 0.09 * k); go = q & (t < turn); share = np.clip((turn - t) / (turn - end), 0, 1); t2 = np.where(go, t + (stop - end) * share, t); d = steps_from(F, extra["leg_" + s], len(P)); d[~q] = 99; t2 = even(t2, d, stop); goal = c.get("ankle_mm", 62) / 1000 * k; ease = c.get("ease_mm", 14) / 1000
                at = np.linspace(0.12 * knee, high_ * 0.9, 24); thick = np.array([A.curve(x, 0.02, 0.2, 1)(np.linspace(0, 6.28, 16)).mean() for x in at]); tight = np.maximum(np.interp(t2, at, thick) + ease, goal); near = q & (t2 < high_ * 0.9); bins = np.round(t2 / 0.03).astype(int)
                have = np.array([r[near & (abs(bins - x) <= 1)].mean() if (near & (abs(bins - x) <= 1)).any() else 1 for x in bins]); factor = np.minimum(1, tight / have)
                if c.get("leg_mm"): full = np.interp(t2, np.linspace(stop, high_ * 0.80, len(c["leg_mm"])), np.array(c["leg_mm"]) / 1000 * k); goal = c["leg_mm"][0] / 1000 * k; factor = np.maximum(full, np.interp(t2, at, thick) + 0.006) / have      # its own cut: how wide the leg is from the hem up
                soft = smooth(high_ * 0.90, high_ * 0.72, t2); factor = 1 + (factor - 1) * soft; new_ = A.point(t2, a, r * factor); P[near] = new_[near]; e = extra["leg_" + s]; _, a, _ = A.split(P[e]); P[e] = A.point(np.full(len(e), stop), a, np.full(len(e), goal)); pin[e] = 1
                if c.get("leg_mm"): way = 1 if s == "l" else -1; w_ = smooth(high_ * 0.86, high_ * 0.70, t2) * near; P[:, 0] += way * np.maximum(0.004 * k * w_ - P[:, 0] * way, 0) * (w_ > 0)      # wide legs stay on their own side
        out.update({f"{name}.P": P, f"{name}.F": F, f"{name}.UV": UV, f"{name}.idx": idx, f"{name}.w": w, f"{name}.pin": pin, f"{name}.names": ["fine", "mass", "stiff", "bend", "large", "frames"], f"{name}.values": [1, c.get("mass", 0.25), c.get("stiff", 18), c.get("bend", 0.4), c.get("large", 0.05), 35]})
        for n, l in extra.items(): out[f"{name}.ring.{n}"] = np.array(l)
    return out


def inward(P, F, ring):
    """For each point of an open edge, the way back into the cloth."""
    on, d, n = set(map(int, ring)), np.zeros_like(P), np.zeros(len(P))
    for f in F:
        f = ids(f)
        for a, b in zip(f, f[1:] + f[:1]):
            for i, j in ((a, b), (b, a)):
                if i in on and j not in on: d[i] += P[j] - P[i]; n[i] += 1
    d = d[ring] / np.maximum(n[ring], 1)[:, None]; return unit(d + 0.5 * (np.roll(d, 1, 0) + np.roll(d, -1, 0)))


def off(rows, below, gap):
    """Lifts the visible rows of a band off what lies below it, evenly all around."""
    t = cKDTree(below[0]); R = np.array(rows); n = R.shape[1]; o = unit((R[2] - R[2].mean(0)) * [1, 1, 0]); need = np.zeros(n)
    for r, g in ((1, gap), (2, gap), (3, gap)): d, i = t.query(R[r], k=6); need = np.maximum(need, (g - ((R[r][:, None] - below[0][i]) * below[1][i]).sum(-1).min(1)).clip(0, 0.03))
    for _ in range(6): need = np.maximum(need, (np.roll(need, 1) + np.roll(need, -1)) / 2 * 0.98)
    R[1:] += o * need[:, None]; R[0, :, :2] = (R[1] - o * 0.0015)[:, :2]; return R      # the edge of the cloth ends behind the band all around


def trims(h, M, spec, name, P, F, rings, under=None, below=None):
    """Collar, cuffs, and hems, as rows of points that start at the open edges. Every strip: rows (k, n, 3), and what it is made of."""
    L = limbs(h, M); k = h.scale / 0.1; c = spec["clothes"][name]; around = Limb(under, L["trunk"].a, L["trunk"].a + UP, np.array([0, -1.0, 0])) if under is not None else None; N = normals(P, F); rib = c.get("trim") == "rib"; out = []
    def row(ring, d, up, out_): return P[ring] + d * up + N[ring] * out_
    for n, ring in rings.items():
        p = P[ring]; d = inward(P, F, ring)
        if n == "waist": continue
        if n == "neck":
            J = lambda b: M[IX[b], :3, 3]; A = Limb(h.V[h.body[on_arm(h.body) < 0.4]], J("neck"), J("head"), np.array([0, -1.0, 0])); s, a, r = A.split(p); top = s + 0.034; goal = A.point(top, a, np.array([A.curve(t, 0.01, 0.1, 3)(np.array([x]))[0] for t, x in zip(top, a)]) + 0.004); way = unit(goal - p); high_ = c.get("collar_mm", 19) / 1000; o = unit(N[ring] - way * (N[ring] * way).sum(1, keepdims=True))
            rows = [p, p + way * 0.0015 + o * 0.0022, p + way * high_ * 0.55 + o * 0.0022, p + way * high_ + o * 0.0012, p + way * (high_ + 0.0008) - o * 0.0008, p + way * (high_ - 0.010) - o * 0.0016]
        elif n.startswith("cuff") and c["cut"] == "long":
            A = L["arm_" + n[-1]]; s, a, r = A.split(p); s0 = s.mean(); at = lambda t, o: A.point(t, a, A.curve(max(t, 0.004))(a) + o); rows = [p, at(s0 - 0.0015, 0.0078), at(s0 - 0.022 * k, 0.0062), at(s0 - 0.046 * k, 0.0058), at(s0 - 0.048 * k, 0.0036), at(s0 - 0.036 * k, 0.0008)]
        elif n == "hem" and rib:
            A = around; s, a, r = A.split(p); s0 = s.mean(); w = c.get("band_mm", 55) / 1000 * k; wide = np.max([A.curve(s0 - w * f, 0.02, order=4)(a) for f in (0, 0.5, 1)], 0); at = lambda t, o: A.point(t, a, wide + o); rows = [p, at(s0 - 0.0015, 0.0072), at(s0 - w / 2, 0.0062), at(s0 - w, 0.0055), at(s0 - w - 0.0015, 0.0038), at(s0 - w + 0.014, 0.0022)]
            if below is not None and spec.get("toon"): rows = off(rows, below, 0.004); P[ring] = rows[0]
        else: rows = [p, row(ring, d, -0.0008, -0.0012), row(ring, d, 0.0012, -0.0026), row(ring, d, 0.016, -0.0030)]
        out.append({"name": n, "ring": np.array(ring), "rows": np.array(rows), "rib": len(rows) > 4})
    return out
