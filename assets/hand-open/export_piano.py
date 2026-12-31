"""Writes the hand that plays the piano for media/piano/make.py: unposed, with few triangles, and with the weights of the bones it follows. The browser bends it (web/src/engine/pianist.ts).

    .tools/blender/blender -b --factory-startup -P assets/hand-open/export_piano.py"""
import pathlib, sys
R = pathlib.Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "pipeline"), str(R / "assets/hand-open")]
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from handkit import *

p, f, uv, w, soft, r = high(None); M = np.stack([np.eye(4)] * len(BONES)); hide = r[:, 1] < -0.092
for i in range(1, 6): x, s, z = local(i, r); hide |= (w[:, B[f"f{i}c"]] > 0.85) & (z > -1) & (outline(i, x, s) < -2.3) & (s < NAIL[i][2] - 8)
o = low(p, f, uv, soft, 5200, hide); finish(o, p, f, soft, None); tree = BVHTree.FromPolygons(p.tolist(), f.tolist()); out = {}


def corners(o):
    """Triangles with a point for every different place, normal, and texture coordinate."""
    me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", t); v = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", v)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); n = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", n); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", u)
    a = np.concatenate([co.reshape(-1, 3)[v], n.reshape(-1, 3), u.reshape(-1, 2)], 1)[t]; q, back = np.unique(a.round(5), axis=0, return_inverse=True); return q, back.ravel().reshape(-1, 3)


def keep(name, o, weight):
    q, t = corners(o); W = weight(q[:, :3]); top = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, top, 1); ww /= ww.sum(1, keepdims=True); out.update({f"{name}_v": q, f"{name}_t": t, f"{name}_b": top, f"{name}_w": ww}); print(f"  {name}: {len(q)} points, {len(t)} triangles")


def near(q):
    W = []
    for v in q: at, _, k, _ = tree.find_nearest(Vector(v)); c = f[k]; a = 1 / (np.linalg.norm(p[c] - np.array(at), axis=1) + 1e-6); W.append((w[c] * a[:, None]).sum(0) / a.sum())
    return np.array(W)


keep("skin", o, near); parts = []; owner = []
for i in range(1, 6):
    q, g, u = nail(i); me = bpy.data.meshes.new("nail"); me.from_pydata(q.tolist(), [], g.tolist()); me.uv_layers.new(name="UVMap").data.foreach_set("uv", u[g].astype(np.float32).ravel()); n = add(f"nail{i}", me, "nail-hand", role="dynamic"); smooth(n, 60)
    q, t = corners(n); parts.append((q, t + sum(len(x[0]) for x in parts))); owner += [B[f"f{i}c"]] * len(q)
b = np.zeros((len(owner), 4), int); b[:, 0] = owner; ww = np.zeros((len(owner), 4)); ww[:, 0] = 1; out.update(nails_v=np.concatenate([x[0] for x in parts]), nails_t=np.concatenate([x[1] for x in parts]), nails_b=b, nails_w=ww)
one = lambda q: np.eye(len(BONES))[np.full(len(q), B["forearm"])]
keep("sleeve", sleeve(M, r, end=0.42), one)
(R / "build/piano").mkdir(parents=True, exist_ok=True)
np.savez(R / "build/piano/hand.npz", **out, joints=np.array(JOINT), frames=np.array([np.stack(FRAME[i]) for i in range(1, 6)]))
