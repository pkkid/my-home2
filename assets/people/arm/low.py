"""Brings the plain arm down to few triangles. Every point that is left knows where on the full arm it lies, so the same few triangles fit every person and every grip.

    .tools/blender/blender -b --factory-startup -P assets/people/arm/low.py

Writes build/arms/low.npz: t (triangles), i and k (three points of the full arm for each point, and their shares), uv."""
import pathlib, sys
R = pathlib.Path(__file__).resolve().parents[3]; OUT = R / "build/arms"
import bmesh, bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HAND, ARM, FROM = 6000, 3400, 0.12      # triangles, and how far below the shoulder the skin begins. Everybody wears at least a T-shirt
bpy.ops.wm.read_factory_settings(use_empty=True); D = np.load(OUT / "plain-dense.npz"); at = np.load(OUT / "plain-places.npz")["places"][:, 0]; W = D["w"]; names = [str(b) for b in np.load(OUT / "plain.npz")["bones"]]; p, f, uv = D["p"].astype(float), D["f"], D["uv"]
keep = at[f].min(1) > FROM; keep &= W[f][:, :, names.index("shoulder")].max(1) < 0.7; g = f[keep]; me = bpy.data.meshes.new("skin"); me.from_pydata(p.tolist(), [], g.tolist()); me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[keep].astype(np.float32).ravel())
bm = bmesh.new(); bm.from_mesh(me); L = bm.loops.layers.uv.active; bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
for e in bm.edges:
    if len(e.link_loops) == 2: a, b = e.link_loops; e.seam = (a[L].uv - b.link_loop_next[L].uv).length > 1e-5 or (a.link_loop_next[L].uv - b[L].uv).length > 1e-5
bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("skin", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
# Hand and arm are thinned one after the other. Together, nearly nothing would be left of the smooth arm, which bends as well.
tree = BVHTree.FromPolygons(p.tolist(), f.tolist())
for part, budget in (("hand", HAND), ("arm", ARM)):
    me = o.data; hand = at[[f[tree.find_nearest(q.co)[2]][0] for q in me.vertices]] > 1.9; mine = hand == (part == "hand"); v = o.vertex_groups.new(name=part); [v.add([int(k)], 1.0, "REPLACE") for k in np.flatnonzero(mine)]; tris = np.array([(len(q.vertices) - 2, all(mine[i] for i in q.vertices)) for q in me.polygons]); own_ = int((tris[:, 0] * tris[:, 1]).sum()); rest = int(tris[:, 0].sum()) - own_
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = (rest + budget) / (rest + own_); m.use_collapse_triangulate = True; m.vertex_group = part; m.vertex_group_factor = 1.0; bpy.ops.object.modifier_apply(modifier="d")
me = o.data
q = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", q); q = q.reshape(-1, 3); t = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", t); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", u); u = u.reshape(-1, 2)
both = np.concatenate([t[:, None], np.round(u * 16384).astype(int)], 1); own, idx = np.unique(both, axis=0, return_inverse=True); first = np.full(len(own), -1); first[idx.ravel()[::-1]] = np.arange(len(t))[::-1]; T = idx.reshape(-1, 3); P = q[own[:, 0]]; I, K = np.zeros((len(P), 3), int), np.zeros((len(P), 3))
for n, c in enumerate(P):
    s, _, k, _ = tree.find_nearest(Vector(c)); best = None
    for tri in ((0, 1, 2), (0, 2, 3)):
        a = p[f[k][list(tri)]]; w = np.linalg.lstsq(np.vstack([a.T, [10, 10, 10]]), np.r_[np.array(s), 10], rcond=None)[0]; bad = -w.min()
        if best is None or bad < best[0]: best = bad, f[k][list(tri)], w
    w = best[2].clip(0); I[n], K[n] = best[1], w / w.sum()
np.savez(OUT / "low.npz", t=T, i=I, k=K, uv=u[first]); print("low:", len(P), "points", len(T), "triangles, on the hand", int((at[I[T[:, 0], 0]] > 1.95).sum()), "off by", np.abs((p[I] * K[..., None]).sum(1) - P).max() * 1000, "mm")
