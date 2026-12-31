"""Shades, blinds, and curtains that open and close.

Cloth that folds up cannot turn on a hinge. So a cover is built twice from the same points, once open and once closed. The mesh is the open one, as the house starts.
Every point also carries its place and direction when closed (_SHUT and _SHUTN, in the axes of the object). web/src/engine/covers.ts moves the points from one to the other,
and pose() in whole.py swaps them for baking. The front of a cover faces -Y, the window is behind it.
In asset.json, "covers" says how it moves: {"say": "shade", "kind": "drop" or "slide", "parts": [...], "area": [width, height] of what it covers}.
"fixed": true is for curtains that always stay open: they still stir in moving air and get no light from behind a closed shade, but nobody can close them.
"""
import math, random
import bpy, numpy as np
from .common import add, material_spec


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def along(P, axis):
    """The way a grid runs at every point. The longer of the two pieces that meet there counts more, so that narrow bends do not make the flat parts look round."""
    d = np.diff(P, axis=axis); w = (d ** 2).sum(-1, keepdims=True) + 1e-14; d = unit(d) * w; none = np.zeros_like(np.take(d, [0], axis)); return unit(np.concatenate([none, d], axis) + np.concatenate([d, none], axis))


class Two:
    """Collects the points of one object in both poses."""
    def __init__(self): self.v, self.n, self.uv, self.f = ([], []), ([], []), [], []; self.many = 0

    def put(self, P, N, uv, faces):
        for k in (0, 1): self.v[k].append(np.asarray(P[k], float).reshape(-1, 3)); self.n[k].append(np.asarray(N[k], float).reshape(-1, 3))
        self.uv.append(np.asarray(uv, float).reshape(-1, 2)); self.f += [[i + self.many for i in q] for q in faces]; self.many += len(self.v[0][-1])

    def grid(self, A, B, uv, flip=False, N=None):
        """A sheet of points [row][column], open and closed. Its front is where columns x rows points to."""
        m, n = A.shape[:2]; s = -1 if flip else 1; N = N or [unit(np.cross(along(P, 1), along(P, 0))) * s for P in (A, B)]
        q = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]; self.put((A, B), N, uv, [f[::-1] for f in q] if flip else q)

    def cloth(self, A, B, uv, thick=0.0011):
        """A cloth with two sides and closed edges."""
        N = [unit(np.cross(along(P, 1), along(P, 0))) for P in (A, B)]; F, K = ([P + n * thick / 2 * s for P, n in zip((A, B), N)] for s in (1, -1)); self.grid(*F, uv, N=N); self.grid(*K, uv, flip=True, N=[-n for n in N])
        for pick, turn in ((np.s_[0, :], False), (np.s_[-1, :], True), (np.s_[:, 0], True), (np.s_[:, -1], False)):
            a, b = ([np.stack([k[pick], f[pick]]) for k, f in zip(K, F)]); self.grid(np.stack([K[0][pick], F[0][pick]]), np.stack([K[1][pick], F[1][pick]]), np.stack([uv[pick]] * 2), flip=turn)

    def loop(self, S, x, move, uv_m=(1, 1), curve=None):
        """A bar along x with the outline S [(y, z), ...], counterclockwise as seen from +x, that keeps its shape. x: its two ends. move: what happens to points, (points, pose) -> points."""
        S = np.asarray(S, float); C = np.concatenate([S, S[:1]]); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); xs = np.asarray(x, float)
        for k in range(len(S)):                                     # every side is flat
            P = np.array([[(a, *C[k + d]) for a in xs] for d in (0, 1)]); uv = np.array([[(a / uv_m[0], far[k + d] / uv_m[1]) for a in xs] for d in (0, 1)]); self.grid(move(P, 0), move(P, 1), uv, flip=True)
        mid = S.mean(0)
        for a, flip in ((xs[0], True), (xs[-1], False)):
            P = np.array([(a, *mid), *((a, *p) for p in S)]); n = len(S); fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]; q = [move(P, k) for k in (0, 1)]; N = [np.tile(unit(np.cross(p[1] - p[0], p[2] - p[0])) * (-1 if flip else 1), (n + 1, 1)) for p in q]
            self.put(q, N, P[:, 1:] / uv_m, [f[::-1] for f in fs] if flip else fs)

    def ring(self, S, at, segments=20):
        """Something round, such as a metal ring: outline S [(radius, along its axis), ...], closed. at: for both poses its middle and its axis."""
        S = np.asarray(S, float); C = np.concatenate([S, S[:1]]); t = np.linspace(0, 2 * math.pi, segments + 1); out = []
        for mid, axis in at: w = unit(np.asarray(axis, float)); u = unit(np.cross((0, 0, 1), w)); v = np.cross(w, u); out.append(np.array([[np.asarray(mid) + (u * math.cos(a) + v * math.sin(a)) * r + w * h for r, h in C] for a in t]))
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); uv = np.stack(np.meshgrid(far, t * S[:, 0].mean()), -1); self.grid(out[0], out[1], uv, flip=np.sum(S[:, 0] * (np.roll(S[:, 1], -1) - np.roll(S[:, 1], 1))) > 0)

    def tube(self, a, b, r, seg=6):
        """A cord along the points a, and along b when closed."""
        out = []
        for p in (np.asarray(a, float), np.asarray(b, float)):
            d = unit(np.gradient(p, axis=0)); x = unit(np.cross(d[0], (0.3, 0.5, 0.8))); L = []
            for q, w in zip(p, d): x = unit(x - w * (x @ w)); y = np.cross(w, x); L.append([q + (x * math.cos(t) + y * math.sin(t)) * r for t in np.linspace(0, 2 * math.pi, seg + 1)])
            out.append(np.array(L))
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.asarray(b, float), axis=0), axis=1))]); self.grid(*out, np.stack(np.meshgrid(np.linspace(0, 2 * math.pi * r, seg + 1), far), -1), flip=True)

    def done(self, name, mat, role="dynamic", meters=False):
        """meters: the texture places are still in meters."""
        a, b = (np.concatenate(v) for v in self.v); na, nb = (np.concatenate(n) for n in self.n); uv = np.concatenate(self.uv) / (material_spec(mat).get("size_m", (1, 1)) if meters else 1); me = bpy.data.meshes.new(name); me.from_pydata(a.tolist(), [], self.f); lay = me.uv_layers.new(name="UVMap")
        at = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", at); lay.data.foreach_set("uv", uv[at].astype(np.float32).ravel()); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(na.tolist())
        for n, v in (("_SHUT", b), ("_SHUTN", nb)): me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel())
        o = add(name, me, mat, role=role); return o


def shut(o, on, keep={}):
    """Shows an object closed or open. For baking, for pictures, and for tests."""
    if "_SHUT" not in o.data.attributes: return
    if o.name not in keep:
        o.data = o.data.copy() if o.data.users > 1 else o.data; n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); N = np.empty(n * 3, np.float32); at = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get("vertex_index", at); c = np.empty(len(at) * 3, np.float32); o.data.corner_normals.foreach_get("vector", c)
        N = N.reshape(-1, 3); N[at] = c.reshape(-1, 3); keep[o.name] = [v, N.copy(), False]
    v, N, now = keep[o.name]
    if now == bool(on): return
    if on: v, N = np.empty_like(v), np.empty_like(N).ravel(); o.data.attributes["_SHUT"].data.foreach_get("vector", v); o.data.attributes["_SHUTN"].data.foreach_get("vector", N)
    o.data.vertices.foreach_set("co", v); o.data.update(); o.data.normals_split_custom_set_from_vertices(N.reshape(-1, 3).tolist()); keep[o.name][2] = bool(on); o.data.update()


# ---------------------------------------------------------------- shades

RAIL = [(-0.0135, 0.0), (0.0135, 0.0), (0.0165, 0.003), (0.0165, 0.015), (0.0140, 0.019), (-0.0140, 0.019), (-0.0165, 0.015), (-0.0165, 0.003)]
def cellular(W, drop, cloth, plastic, pitch=0.0195, seed=4):
    """A honeycomb shade, all the way up: pressed cells between the head rail, which the asset builds, and a bottom rail with a small pull. drop: how far the bottom rail comes down."""
    x = W / 2; top, low = 0.1160, 0.0185; n = round((top - low + drop) / pitch); r = random.Random(seed); su, sv = material_spec(cloth).get("size_m", (1, 1)); xs = np.linspace(-x + 0.004, x - 0.004, 6); C = Two(); P, uv = [[], []], []
    for i in range(n):                                              # each cell sticks out at the front and the back. Hanging, it is flatter
        for k, out in ((0.04, 0), (0.46, 1), (0.54, 1), (0.96, 0)):
            wob = [r.uniform(-1, 1) for _ in xs]
            for pose, (h, deep, fine) in enumerate((((top - low) / n, 0.0148, 0.0003), ((top - low + drop) / n, 0.0098, 0.0005))): P[pose].append([(a, -(0.0032 + (deep - 0.0032) * out) - w * fine * out, top - h * (i + k) + w * fine * 0.25) for a, w in zip(xs, wob)])
            uv.append([(a / su, (i + k) * pitch * 1.15 / sv) for a in xs])
    A, B = (np.array(p)[::-1] for p in P); uv = np.array(uv)[::-1]; back = lambda p: p * (1, -1, 1); C.grid(A, B, uv); C.grid(back(A), back(B), uv, flip=True)
    for j, flip in ((0, True), (-1, False)): C.grid(*(np.stack([p[:, j], back(p)[:, j]], 1) for p in (A, B)), np.stack([uv[:, j]] * 2, 1), flip=flip)
    C.done("cloth", cloth); R = Two(); down = lambda P, k: P - (0, 0, drop * k); R.loop(RAIL, (-x + 0.0035, x - 0.0035), down)
    R.loop([(-0.0225, 0.0045), (-0.0160, 0.0045), (-0.0160, 0.0085), (-0.0225, 0.0075)], (-0.030, 0.030), down); R.done("rail", plastic)


def roman(W, drop, cloth, seed=1, tuck=None):
    """The hanging cloth of a woven roman shade: soft folds under the valance, which the asset builds. Down, it stays relaxed: from seam to seam the cloth swells
    out a little, fuller toward the bottom, hangs over the seam below, and lies double there. tuck: a denser cloth for the narrow strips where it does, because light does not know how many layers it passes."""
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 12); wave = lambda x, a, k, s=0: a * (np.sin(x * k + ph[0] + s) + 0.6 * np.sin(x * k * 2.3 + ph[1] + s * 2) + 0.35 * np.sin(x * k * 4.1 + ph[2] + s * 3)) / 1.95; double = Two()
    w = W / 2 - 0.022; top, seam = 0.292, 0.125; size = (top - seam + drop) ; n = 5; tall = (size - 0.02) / n; xs = np.linspace(-w, w, 33); su, sv = material_spec(cloth)["size_m"]; A, B, uv = [], [], []
    ks = (0, 0.06, 0.16, 0.3, 0.42, 0.5, 0.58, 0.7, 0.84, 0.94); swell = dict(zip(ks, (0, 0.10, 0.27, 0.52, 0.72, 0.83, 0.92, 1.0, 0.90, 0.42))); hang = dict(zip(ks, (0, 0.055, 0.15, 0.29, 0.42, 0.52, 0.63, 0.80, 0.985, 1.04)))      # down: how far out, and how low
    for i in range(n):                                              # up, every length of cloth hangs as a loop from its seam, the lower ones in front of the upper ones
        for k in ks:
            loop = math.sin(math.pi * k); deep = 0.062 - 0.0035 * i if i else 0.0; hem = seam - 0.026 * i
            z0 = (top + (seam - top) * k if not i else hem + 0.026 * (1 - k) - deep * loop) - 0.0; y0 = -0.002 - 0.0045 * i - 0.0075 * (1 - math.cos(2 * math.pi * k)) / 2 * (i > 0) - (0.006 * k if not i else 0.0)
            z1 = top - tall * (i + k); y1 = -0.004 - (0.013 + 0.0022 * i) * swell[k] * (1 + wave(xs, 0.22, 2.6, i * 1.7)); low = top - tall * (i + hang[k])
            A.append(np.stack([xs, y0 + wave(xs, 0.0016, 4.2, i), z0 + wave(xs, 0.0018, 3.1, i) * (loop if i else k)], 1)); B.append(np.stack([xs, y1 + wave(xs, 0.0016, 3.4, i + k), low + wave(xs, 0.0010, 4.0, i * 0.4) * (i + k) / n], 1)); uv.append(np.stack([xs / su, np.full(len(xs), z1 / sv)], 1))
        if tuck and i < n - 1: a, b, u = (np.array(q[-2:])[::-1] for q in (A, B, uv)); double.cloth(a + (0, 0.0026, 0), b - (0, 0.0022, 0), u, 0.0008)      # up, it hides behind the cloth
    for k in (0.0, 0.5, 1.0):                                       # the hem, a fold of double cloth
        z = -0.0
        A.append(np.stack([xs, -0.026 - 0.001 * k + wave(xs, 0.0014, 4.0), 0.021 - 0.019 * k + wave(xs, 0.0009, 3.0)], 1)); B.append(np.stack([xs, -0.0055 + wave(xs, 0.0014, 3.4, 5), 0.021 - drop - 0.019 * k + wave(xs, 0.0010, 4.0, 2)], 1)); uv.append(np.stack([xs / su, np.full(len(xs), (0.021 - drop - 0.019 * k) / sv)], 1))
    A, B, uv = (np.array(q)[::-1] for q in (A, B, uv)); low = min(A[..., 2].min(), 0); A[..., 2] -= low; C = Two(); C.cloth(A, B, uv, 0.0012); C.done("cloth", cloth)
    if tuck:
        for v in double.v[0]: v[..., 2] -= low
        double.done("tuck", tuck)


def slats(W, drop, plastic, cord, pitch=0.044, tilt=48, top=0.0775, seed=3):
    """The slats of a two-inch blind with their bottom rail and cords. Up they lie flat on each other, down they are tilted, the inner edge up."""
    X = W / 2; n = round((top - 0.0162 + drop) / pitch); r = random.Random(seed); S = Two(); z0 = 0.0162; step = (top - z0) / n; high = (top - z0 + drop) / n; a = math.radians(tilt)
    up = [(-0.025, 0), (-0.013, 0.0014), (0, 0.0019), (0.013, 0.0014), (0.025, 0)]; sec = np.array([(y, h) for y, h in up[::-1]] + [(y, h - 0.0016) for y, h in up])
    for i in range(n):
        dy, dx, lean = r.uniform(-0.0010, 0.0010), r.uniform(-0.0012, 0.0012), a + r.uniform(-0.02, 0.02)
        def move(P, k, i=i, dy=dy, dx=dx, lean=lean):
            P = P.copy(); y, z = P[..., 1].copy(), P[..., 2].copy(); t = lean * k; P[..., 1] = y * math.cos(t) + z * math.sin(t) + dy; P[..., 2] = z * math.cos(t) - y * math.sin(t) + (z0 + step * i if not k else z0 - drop + high * (i + 0.5)); P[..., 0] += dx; return P
        S.loop(sec, (-X + 0.006, X - 0.006), move)
    down = lambda P, k: P - (0, 0, drop * k); S.loop([(-0.025, 0.002), (-0.023, 0), (0.023, 0), (0.025, 0.002), (0.025, 0.013), (0.023, 0.015), (-0.023, 0.015), (-0.025, 0.013)], (-X + 0.006, X - 0.006), down); S.done("slats", plastic); C = Two(); m = 9
    for x in (-0.62, 0.0, 0.62):
        for y in (-0.0268, 0.0268):                                 # flat tapes, too thin for edges
            ends = (x - 0.0012, x + 0.0012); A = np.array([[(e, y, 0.004 + (top - 0.004) * k / m) for e in ends] for k in range(m + 1)]); B = np.array([[(e, y, 0.004 - drop + (top - 0.004 + drop) * k / m) for e in ends] for k in range(m + 1)]); uv = B[..., [0, 2]]; C.grid(A, B, uv); C.grid(A + (0, 0.0012, 0), B + (0, 0.0012, 0), uv, flip=True)
    C.done("cords", cord, meters=True)


# ---------------------------------------------------------------- curtains

def folds(width, many, rng, depth, top, bunch=None, loose=1.0, pinch=0.0, middle=0.0, per=8, rows=14, ts=None):
    """A hanging cloth, [row from the bottom][column]. many: how many times it swings from front to back. pinch: how flat the head is, as on hooks instead of rings. middle: how far the head hangs from the middle of the rod."""
    n = many * per; u = np.linspace(0, many, n + 1); ph = rng.uniform(0, 6.28, 40); wide = 1 + 0.15 * rng.normal(size=many + 1); amp = 1 + 0.10 * rng.normal(size=many + 1)
    if bunch: wide[bunch[0]:bunch[1]] *= bunch[2]
    k = np.minimum(u.astype(int), many - 1); base = np.concatenate([[0], np.cumsum(wide[:many])]); x0 = ((base[k] + (u - k) * wide[k]) / base[-1] - 0.5) * width; a0 = amp[k] * (1 - (u - k)) + amp[np.minimum(k + 1, many)] * (u - k)
    H = top - 0.004; ts = ts if ts is not None else np.concatenate([[0, 0.012, 0.031, 0.05], np.linspace(0.085, 0.955, rows - 6), [0.985, 1.0]]); out = []; gap = width / many
    for t in ts:
        free = max(0.0, t - 0.03) ** 0.8 * loose; drift, push = np.zeros(n + 1), np.zeros(n + 1)
        for j in range(5): drift += 0.0065 * free * np.sin(u * (0.55 + 0.42 * j) + ph[j] + t * (1.2 + 0.5 * j)) / (1 + 0.5 * j); push += 0.0050 * free * np.sin(u * (0.7 + 0.55 * j) + ph[10 + j] + t * (1.0 + 0.7 * j)) / (1 + 0.5 * j)
        s = np.sin(np.pi * (u + 0.5)); head = math.exp(-(t / 0.055) ** 2); d = depth * a0 * (1 - 0.10 * free) * (1 - pinch * head); y = middle * head - d * np.sign(s) * np.abs(s) ** (0.80 + 0.18 * free) + push
        # A deep narrow fold is wider at its turns than between them.
        belly = -np.sin(2 * np.pi * (u + 0.5)) * min(0.16 * gap, 0.012) * (depth > gap * 0.5); x = x0 * (1 + 0.010 * free) + drift * min(1.4, gap / 0.03) + belly + 0.005 * free * np.sin(2 * np.pi * u + ph[20]); out.append(np.stack([np.clip(x, -width / 2 - 0.004, width / 2 + 0.004), y, np.full(n + 1, top - H * t)], 1))
    P = np.array(out)[::-1]; P[0, :, 2] = 0.0024 + 0.0018 * np.sin(u * 1.3 + ph[31]); return P


def curtain(cloth, open_w, shut_w, shift, many, depth, shut_depth, top, seed=1, rod=None, metal=None, bunch=None, pinch=0.0, middle=0.0, loose=1.0, ring=(0.0205, 0.0300)):
    """A panel that slides along its rod. open_w and shut_w: how wide it is. shift: how far its middle moves, along x. With metal it hangs on rings at the height rod."""
    A = folds(open_w - 0.012, many, np.random.default_rng(seed), depth, top, bunch, loose, pinch, middle); B = folds(shut_w - 0.012, many, np.random.default_rng(seed), shut_depth, top, None, loose, pinch, middle); B[..., 0] += shift
    su, sv = material_spec(cloth)["size_m"]; row = B[len(B) - 6]; far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(row, axis=0), axis=1))]); uv = np.zeros((*A.shape[:2], 2)); uv[..., 0] = far / su; uv[..., 1] = B[..., 2] / sv; C = Two(); C.cloth(A, B, uv)
    n = A.shape[1]; back = [P + unit(np.cross(along(P, 1), along(P, 0))) * 0.0013 for P in (A, B)]      # hems: cloth folded over
    for pick in (np.s_[:, 0:3], np.s_[:, n - 3:n], np.s_[0:3, :], np.s_[-4:, :]): C.grid(back[0][pick], back[1][pick], uv[pick])      # their other side lies against the cloth
    C.done("cloth", cloth)
    if not metal: return
    R = Two(); a, b = ring; per = (n - 1) // many; S = [(a - 0.0004, 0.0036), (a + 0.002, 0.0050), (b - 0.0003, 0.0026), (b - 0.0003, -0.0026), (a + 0.002, -0.0050), (a - 0.0004, -0.0036)]
    for i in range(many):                                           # rings stand where the cloth crosses the rod
        j = i * per + per // 2; at = []
        for P in (A, B): q = P[-3]; e = q[j + 1] - q[j - 1]; at.append(((q[j][0], q[j][1], rod), (-e[1], e[0], 0)))
        R.ring(S, at, 16)
    R.done("rings", metal, meters=True)
