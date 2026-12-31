"""The arm of every person with all its shapes: muscles, elbow, tendons, knuckles, nails. Sculpted on the plain arm and carried over to each person.

    .tools/blender/blender -b --factory-startup -P assets/people/arm/dense.py

Reads build/arms/*.npz of base.py. Writes build/arms/<id>-dense.npz, and plain-dense.npz with the texture layout that everybody shares, which skin.py paints on.
"""
import pathlib, sys
R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R / "pipeline"), str(R / "assets/hand-open"), str(R / "assets/people/arm")]
import bmesh, bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import handkit as kit
from handkit import B, FRAME, JOINT, NAIL, normals, spread, step, subdivide, unit
OUT = R / "build/arms"; PEOPLE = ["plain", "person-a", "person-b", "person-c", "person-d"]; D = {w: dict(np.load(OUT / f"{w}.npz")) for w in PEOPLE}; NAMES = [str(b) for b in D["plain"]["bones"]]; IX = {n: k for k, n in enumerate(NAMES)}
STRONG = {"plain": 1, "person-a": 1.0, "person-b": 0.40, "person-c": 0.65, "person-d": 0.30}      # how much of muscles, tendons, and veins shows


def layout(v, f, uv):
    """One texture layout for the whole arm, cut along the seams of the body's own one."""
    me = bpy.data.meshes.new("h"); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new("h", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1).astype(np.float32)); bm = bmesh.new(); bm.from_mesh(me); L = bm.loops.layers.uv.active
    for e in bm.edges:
        if len(e.link_loops) == 2: a, b = e.link_loops; e.seam = not ((a[L].uv - b.link_loop_next[L].uv).length < 1e-5 and (a.link_loop_next[L].uv - b[L].uv).length < 1e-5)
    bm.to_mesh(me); bm.free(); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=0.0, iterations=60, no_flip=True, correct_aspect=False); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True, margin_method="FRACTION", margin=0.006, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT")
    q = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", q); q = q.reshape(-1, 4, 2); p = v[f]; a3 = np.linalg.norm(np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]), axis=1) / 2; e1, e2 = q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2; r = np.sqrt(a2 / a3)
    print("layout: filled", round(float(a2.sum()), 3), "one side is", round(float(1 / np.median(r)), 3), "m, stretch", np.percentile(r / np.median(r), [2, 25, 75, 98]).round(2)); bpy.data.objects.remove(o); return q, 1 / np.median(r)


# ---- the plain arm, and places on it
A = D["plain"]; J = A["joints"]; S, E = J[IX["arm"]]; H = J[IX["forearm"]][1]; O = A["elbow"]; Z = np.array([0, 0, 1.0]); X = np.array([1.0, 0, 0])      # O: where the elbow points. At rest the thumb is on the other side of it
def spot(P, x, way, inner=0.0):
    """The point on the skin at a place along the arm, straight out in one direction."""
    a, b = (S, E) if x < 1 else (E, H); c = a + (x - (x >= 1)) * (b - a); d = unit(b - a); way = unit(way - d * (way @ d)); q = P - c; s = q @ way; off = np.linalg.norm(q - s[:, None] * way, axis=1); m = np.where((off < 0.012) & (s > 0) & (s < 0.09))[0]; return c + way * (np.median(s[m]) if len(m) else 0.03)
def path(P, points):
    """How far points are, in mm, from a curve over the skin, and how far along it."""
    q = np.array([spot(P, x, np.asarray(w, float)) for x, w in points]); c = kit.curve(q, 10); best, at = np.full(len(P), 1e9), np.zeros(len(P)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    for k in range(len(c) - 1): e = c[k + 1] - c[k]; t = np.clip((P - c[k]) @ e / max(e @ e, 1e-12), 0, 1); d = np.linalg.norm(P - c[k] - t[:, None] * e, axis=1); m = d < best; best[m] = d[m]; at[m] = (L[k] + t[m] * (L[k + 1] - L[k])) / L[-1]
    return best * 1000, at
hump = lambda t, a=0.0, b=1.0: np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) ** 1.2
ends = lambda t, a=0.12: step(0, a, t) * (1 - step(1 - a, 1, t))


def muscles(P, F):
    """What makes it the arm of somebody instead of a tube, in mm out of the skin. Half of it are hollows: a muscle shows by the furrow beside it."""
    N = normals(P, F); h = np.zeros(len(P)); o, i, z = O, -O, Z
    def ridge(points, high, wide, shape=hump): nonlocal h; d, t = path(P, points); h += high * np.exp(-(d / wide) ** 2) * shape(t)
    # upper arm: the biceps in front with a furrow on both sides, the triceps behind, the lower end of the shoulder muscle
    ridge([(0.30, i), (0.55, i), (0.92, i)], 3.2, 24); ridge([(0.34, i * 0.15 + z), (0.55, i * 0.05 + z), (0.82, i * 0.35 + z)], -1.8, 11, ends); ridge([(0.30, i * 0.2 - z), (0.55, -z), (0.88, i * 0.3 - z)], -2.4, 9, ends)
    ridge([(0.28, o + z * 0.8), (0.45, o + z), (0.66, o + z * 0.8)], 2.8, 15); ridge([(0.28, o - z * 0.6), (0.50, o - z * 0.8), (0.74, o - z * 0.8)], 2.4, 15); ridge([(0.66, o), (0.82, o), (0.95, o)], -1.8, 14)
    # elbow: the point of the bone, the hollows beside it, and the knob on the inner side
    ridge([(0.965, o), (1.0, o), (1.05, o)], 4.6, 11.5); ridge([(0.93, o + z * 1.1), (1.0, o + z * 1.0), (1.08, o + z * 0.9)], -2.4, 7.5); ridge([(0.93, o - z), (1.0, o - z), (1.05, o - z)], -2.0, 7); ridge([(0.94, -z + o * 0.25), (0.97, -z + o * 0.2), (1.0, -z + o * 0.2)], 2.4, 10)
    # lower arm: the long muscle on the thumb side that starts above the elbow, the ones that lift the hand, those that bend the fingers, and the edge of the ulna between them
    ridge([(0.80, z + i * 0.7), (1.02, z + i * 0.9), (1.25, i + z * 0.5), (1.62, i)], 3.8, 16); ridge([(1.05, z + o * 0.25), (1.25, z + o * 0.15), (1.60, z)], 2.6, 13); ridge([(1.12, z + i * 0.42), (1.35, z * 0.9 + i * 0.6), (1.62, z + i)], -1.5, 5, ends)
    ridge([(1.04, -z), (1.25, -z + i * 0.1), (1.62, -z)], 3.0, 20); ridge([(1.06, o + z * 0.35), (1.35, o + z * 0.25), (1.75, o + z * 0.2)], -1.7, 6, ends); ridge([(1.0, i - z * 0.25), (1.15, i - z * 0.3), (1.40, i - z * 0.6)], -1.6, 7, ends); ridge([(0.98, i + z * 0.1), (1.02, i), (1.06, i - z * 0.1)], -1.6, 11)
    # wrist: two strong tendons inside, one beside the thumb, those of the fingers on the back, and the end of the ulna
    ridge([(1.66, -z + X * -0.05), (1.82, -z + X * -0.08), (1.985, -z + X * -0.08)], 0.8, 3.6, ends); ridge([(1.66, -z - X * 0.30), (1.82, -z - X * 0.36), (1.985, -z - X * 0.42)], 0.7, 3.6, ends); ridge([(1.72, -z + X * 0.9), (1.85, -z + X * 0.95), (1.985, -z + X * 0.95)], 0.6, 4.0, ends)
    ridge([(1.60, z), (1.80, z + X * 0.05), (1.99, z + X * 0.05)], 0.9, 5, ends); ridge([(1.90, z + X * 0.85), (1.935, z + X * 0.8), (1.965, z + X * 0.75)], 2.2, 7.5)
    return N * (h * 0.001)[:, None]


ROUTES = [[(1.93, (-0.45, 0, 1)), (1.80, (-0.8, 0, 0.8)), (1.62, (-1, 0, 0.5)), (1.40, (-1, 0, 0.1)), (1.16, (-1, 0, -0.15)), (0.98, (-1, 0, -0.1)), (0.8, (-1, 0, 0.35)), (0.55, (-0.8, 0, 0.7))],      # the veins of the lower arm: one from the thumb, one from the little finger, and what joins them
          [(1.93, (0.45, 0, 1)), (1.78, (0.75, 0, 0.7)), (1.58, (0.9, 0, 0.1)), (1.36, (0.5, 0, -0.8)), (1.14, (-0.5, 0, -0.9)), (0.98, (-0.8, 0, -0.7)), (0.80, (-0.6, 0, -0.9))], [(1.55, (-1, 0, 0.35)), (1.44, (-0.6, 0, 0.85)), (1.30, (0.1, 0, 1)), (1.2, (0.4, 0, 0.9))],
          [(1.72, (-0.1, 0, -1)), (1.52, (-0.25, 0, -1)), (1.34, (-0.5, 0, -0.9)), (1.12, (-0.85, 0, -0.45))], [(1.72, (0.85, 0, 0.5)), (1.62, (0.4, 0, 1)), (1.50, (-0.3, 0, 1)), (1.42, (-0.9, 0, 0.5))]]


def veins(P, F): return sum(a * np.exp(-(d / 1.9) ** 2) * ends(t, 0.1) for a, (d, t) in zip((0.62, 0.5, 0.42, 0.34, 0.4), (path(P, r) for r in ROUTES)))


def hand(W):
    """The weights as the hand kit knows them: it has one bone for everything above the wrist."""
    w = np.zeros((len(W), len(B)))
    for n, k in IX.items(): w[:, B[n if n in B else "forearm"]] += W[:, k]
    return w


def frames(p, f, edge): n = normals(p, f); t = p[edge] - p; t -= n * (t * n).sum(1, keepdims=True); t /= np.linalg.norm(t, axis=1, keepdims=True); return np.stack([t, np.cross(n, t), n], 1)


def alike(a, b):
    """Size, turn, and shift that lay points a on b."""
    ca, cb = a.mean(0), b.mean(0); U, s, Vt = np.linalg.svd((a - ca).T @ (b - cb)); d = np.array([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); T = Vt.T @ np.diag(d) @ U.T; k = (s * d).sum() / ((a - ca) ** 2).sum(); return k, T, cb - k * T @ ca


uv, SIZE = layout(A["points"].astype(float), A["faces"], A["uv0"]); base = {w: D[w]["points"].astype(float) for w in PEOPLE}
P, F, UV, W = subdivide(base["plain"], A["faces"], 3, uv, A["weights"]); edge = np.zeros(len(P), int); edge[F.ravel()] = np.roll(F, -1, 1).ravel(); wh = hand(W); fine = kit.sculpt(P, F, wh); big = muscles(P, F); vein = normals(P, F) * (veins(P, F) * 0.001)[:, None]; fade = 1 - step(0.02, 0.10, W[:, IX["shoulder"]]); big *= fade[:, None]
nailed = np.stack([W[:, IX[f"f{i}c"]] for i in range(1, 6)], 1); print("points", len(P), "faces", len(F)); Fr = frames(P, F, edge); loc = lambda off: np.einsum("nij,nj->ni", Fr, off); fine_, big_, vein_ = loc(fine), loc(big), loc(vein); arm = W[:, [IX[b] for b in ("forearm", "arm", "armtwist", "shoulder")]].sum(1)
def along(q):
    u, v = np.clip((q - S) @ (E - S) / ((E - S) @ (E - S)), -1, 1), np.clip((q - E) @ (H - E) / ((H - E) @ (H - E)), 0, 9); a, b = S + u[:, None] * (E - S), E + v[:, None] * (H - E); return np.where(np.linalg.norm(q - b, axis=1) < np.linalg.norm(q - a, axis=1), 1 + v, u)
N0 = normals(spread(P, F, 20), F); np.savez(OUT / "plain-places.npz", places=np.stack([along(P), veins(P, F), N0 @ O, N0 @ Z], 1).astype(np.float32), hand=wh.astype(np.float32), elbow=O)      # for the painting: how far along the arm, veins, toward the elbow, toward the back of the hand
for w in PEOPLE:
    p = P if w == "plain" else subdivide(base[w], A["faces"], 3)[0]; fr = Fr if w == "plain" else frames(p, F, edge); g = STRONG[w]
    local = np.sqrt(spread(np.linalg.norm(p[edge] - p, axis=1) ** 2, F, 30) / spread(np.linalg.norm(P[edge] - P, axis=1) ** 2, F, 30)); small = np.clip(local, 0.6, 1.4)      # what is sculpted grows and shrinks with the arm
    k_nail = np.clip(nailed.max(1) * 1.5 - 0.3, 0, 1); veil = (k_nail + (1 - k_nail) * (0.45 + 0.55 * g))[:, None]; off = fine_ * veil + big_ * (0.35 + 0.65 * g) + vein_ * g; q = p + np.einsum("nij,ni->nj", fr, off) * small[:, None]
    nails = []
    for i in range(1, 6):
        m = W[:, IX[f"f{i}c"]] > 0.92; np_, nf, nu = kit.nail(i); k, T, t = alike(P[m], p[m]); nails.append(np_ * k @ T.T + t); (print(w, "nail", i, "size", round(float(k), 3)) if w in ("person-a", "person-d") else None)
    soft = spread(normals(q, F), F, 14); soft /= np.linalg.norm(soft, axis=1, keepdims=True); np.savez(OUT / f"{w}-dense.npz", p=q.astype(np.float32), f=F, uv=UV, w=W.astype(np.float32), n=normals(q, F).astype(np.float32), soft=soft.astype(np.float32), size=SIZE, base=p.astype(np.float32), nails=np.array(nails).astype(np.float32), nail_f=nf, nail_uv=nu, small=small.astype(np.float32)); print(w, "done")
