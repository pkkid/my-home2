"""Plush blanket folded once, laid across the foot of the bed at a slight angle, hanging over the foot and the window side.
It lies on the real surface of the duvet (assets/duvet-gray-pintuck/surface.npz, written by the build of the duvet), bridges its tucks, and has a soft rolled hem."""
import math
import numpy as np
from bl.common import *
import clothkit as cloth, drape
from clothkit import wobble

PLUSH = "plush-gray-brushed"
WIDE, DEEP, STEP = 1.86, 0.98, 0.0115                       # folded size, and the distance between points
MID, TURN = (0.165, -1.335), 5.0                            # where its middle lies on the duvet, in the duvet's own flat coordinates, and how it is turned
UNDER, OVER = 0.0085, 0.0225                                # middle of the lower and the upper layer above the duvet
HEM = 0.0078


def sample(A, U, V, u, v):
    """Smooth lookup of a grid at any points."""
    x, y = np.clip((u - U[0]) / (U[1] - U[0]), 0, len(U) - 1.001), np.clip((v - V[0]) / (V[1] - V[0]), 0, len(V) - 1.001); i, j = x.astype(int), y.astype(int); s, t = (x - i)[..., None], (y - j)[..., None]
    return (A[j, i] * (1 - s) + A[j, i + 1] * s) * (1 - t) + (A[j + 1, i] * (1 - s) + A[j + 1, i + 1] * s) * t


def lying():
    """The blanket as one sheet on the bed: points, directions away from the duvet."""
    d = np.load(ROOT / "assets/duvet-gray-pintuck/surface.npz"); U, V, P = d["u"].astype(float), d["v"].astype(float), d["P"].astype(float); S = drape.blur(P, 60); N = drape.blur(drape.normals(S), 20); N /= np.linalg.norm(N, axis=2, keepdims=True)
    bump = ((P - S) * N).sum(-1); pad = np.pad(bump, 2, mode="edge"); high = np.max([np.roll(np.roll(pad, a, 0), b, 1) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)], 0)[2:-2, 2:-2]; high = drape.blur(high[..., None], 10)
    na, nb = round(WIDE / STEP), round(DEEP / STEP); a, b = np.linspace(-WIDE / 2, WIDE / 2, na + 1), np.linspace(-DEEP / 2, DEEP / 2, nb + 1); aa, bb = np.meshgrid(a, b); t = math.radians(-TURN)
    bow = bb + .014 * np.sin(aa * 2.6 + .6) * (bb / DEEP + .5) + .010 * np.sin(aa * 4.1) * (.5 - bb / DEEP); u, v = MID[0] + aa * math.cos(t) - bow * math.sin(t), MID[1] + aa * math.sin(t) + bow * math.cos(t)
    base, n, top = sample(S, U, V, u, v), sample(N, U, V, u, v), sample(high, U, V, u, v)[..., 0]; n /= np.linalg.norm(n, axis=2, keepdims=True); k = 4
    noise = lambda size, seed, sx=1.0: drape.resample(np.array([[wobble((x * sx, y, 0), size, 1.6, seed) for x, y in zip(r, q)] for r, q in zip(aa[::k, ::k], bb[::k, ::k])]), *aa.shape)
    lift = top * .92 + .003 + .011 * np.maximum(0, noise(.17, 5, .55)) + .008 * np.maximum(0, noise(.09, 11, .5)) + .010 * np.maximum(0, noise(.30, 8))        # long soft ripples
    goal = base + n * lift[..., None]
    def hit(P, before): h = ((P - base) * n).sum(-1); return P + n * np.maximum(0, top * .9 + .001 - h)[..., None]
    X = drape.settle(goal, STEP, 50, iters=12, scale=1.02 + .016 * noise(.22, 3), goal=goal, hold=.02, gravity=.8, bend=.22, shear=.3, drag=.12, hit=hit); return a, b, aa, bb, X


def layer(name, X, a, b, back=False):
    su, sv = material_spec(PLUSH)["size_m"]; m, n = X.shape[:2]; idx = np.arange(m * n).reshape(m, n); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); F = F[:, ::-1] if back else F
    me = bpy.data.meshes.new(name); me.from_pydata(X.reshape(-1, 3).tolist(), [], F.tolist()); aa, bb = np.meshgrid(a, b); q = np.stack([aa / su, bb / sv], -1).reshape(-1, 2); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", q[F.ravel()].ravel()); o = add(name, me, PLUSH, role="dynamic"); cloth.shade(o); return o


def roll(name, line, r, run):
    """The rolled hem: a soft round edge, stitched down, so its thickness pulses a little."""
    P = np.array(line); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.cross(T, [0, 0, 1.]); up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-6); side = np.cross(up, T); su, sv = material_spec(PLUSH)["size_m"]; k = 5; V, U = [], []
    for i in range(len(P)):
        q = r * (1 + .07 * math.sin(s[i] * 2 * math.pi / .021) + .10 * wobble((s[i], run, 0), .05, 1, 3)) * (1 if 0 < i < len(P) - 1 else .5)
        for j in range(k): t = 2 * math.pi * j / k; V.append(P[i] + (up[i] * math.cos(t) + side[i] * math.sin(t)) * q); U.append((s[i] / su, t * r / sv + run))
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(P) - 1) for j in range(k)] + [tuple(range(k))[::-1], tuple(range((len(P) - 1) * k, len(P) * k))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in V], [], F); uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li in p.loop_indices: i = me.loops[li].vertex_index; x, y = U[i]; uv.data[li].uv = (x, y + (2 * math.pi * r / sv if i % k == 0 and len(p.vertices) == 4 and any(me.loops[l].vertex_index % k == k - 1 for l in p.loop_indices) else 0))
    o = add(name, me, PLUSH, role="dynamic"); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); cloth.shade(o); return o


def build():
    a, b, aa, bb, X = lying(); N = drape.blur(drape.normals(X), 3); N /= np.linalg.norm(N, axis=2, keepdims=True); da, db = np.gradient(X, axis=1), np.gradient(X, axis=0); da /= np.linalg.norm(da, axis=2, keepdims=True); db /= np.linalg.norm(db, axis=2, keepdims=True)
    loft = np.array([[wobble((x, y, 0), .14, .004, 17) for x in a] for y in b]); head = np.clip((b - b[-1] + .10) / .10, 0, 1)[:, None]
    # one cloth: the lower layer from the foot to the head, around the fold, and back on top. The upper layer ends a little earlier at the foot and slid a little sideways
    low = X + N * UNDER; high = X + N * (OVER + loft + .004 * head)[..., None]; mid = (low[-1] + high[-1]) / 2; r = np.linalg.norm(high[-1] - low[-1], axis=1)[:, None] / 2
    fold = [mid - N[-1] * r * math.cos(t) + db[-1] * r * 1.15 * math.sin(t) for t in np.linspace(0, math.pi, 9)]
    strip = 9; path = np.concatenate([low[-strip:-1], np.array(fold), high[-2::-1]], 0); path = path[: len(path)]; runs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=2).mean(1))])
    top = layer("top", path, a, -runs, True); cloth.reduce(top, 6500)
    # what shows of the lower layer: a border along the sides and the foot
    w = 7; parts = [top, layer("low-foot", low[:w][::-1], a, b[:w][::-1]), layer("low-left", low[:, :w], a[:w], b, True), layer("low-right", low[:, -w:][:, ::-1], a[-w:][::-1], b)]
    keep = lambda L: [L[i] for i in range(0, len(L), 3)] + ([L[-1]] if (len(L) - 1) % 3 else [])
    out = .006; parts.append(roll("hem", keep(high[0] - db[0] * out), HEM, 0)); parts.append(roll("hem", keep(low[0] - db[0] * (out + .013) + N[0] * .0005), HEM, .1))
    for k, s, slip in ((0, -1, .010), (-1, 1, .004)):
        parts.append(roll("hem", keep(high[:, k] + s * da[:, k] * (out - slip * .5)), HEM, .2 + k)); parts.append(roll("hem", keep(low[:, k] + s * da[:, k] * (out + slip) + N[:, k] * .0005), HEM, .4 + k))
    o = join("throw", parts); co = cloth.points(o); lo, hi = co.min(0), co.max(0); c = (lo + hi) / 2; o.data.transform(Matrix.Translation((-c[0], -c[1], -lo[2]))); print("in the bed", [round(float(v), 4) for v in (c[0], c[1], lo[2])], "size", (hi - lo).round(3))
