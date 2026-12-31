"""Hangs clothes on a body with Blender's cloth simulation. Runs inside Blender: blender -b -P drape.py -- <in.npz> <out.npz>

The cut of each piece comes in as a coarse mesh. It is made finer, a little too large, and left to fall on the body, so its folds are real
ones. Both come back: the fine cloth for the bump picture, and the coarse one, which is what visitors get.
"""
import sys
import bmesh, bpy, numpy as np

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]; z = np.load(src); out = {}
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene


def mesh(name, P, F):
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], [[i for i in f if i >= 0] for f in F.tolist()]); o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); return o


def points(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); p = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", p); return p.reshape(-1, 3)


def solid(o, thick):
    m = o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = thick; o.collision.thickness_inner = 0.02; o.collision.cloth_friction = 12; o.collision.damping = 0.6


body = mesh("body", z["body.P"], z["body.F"]); solid(body, 0.003)
for k in z["pieces"]:
    if k == "top": solid(mesh("arms", z["body.P"], z["arms.F"]), 0.003)      # they hang beside the hips, where trousers must not catch on them
    k = str(k); P, F, pin, cfg = z[k + ".P"], z[k + ".F"], z[k + ".pin"], dict(zip(z[k + ".names"].tolist(), z[k + ".values"].tolist())); o = mesh(k, P, F); n = len(P)
    o.data.uv_layers.new(name="uv").data.foreach_set("uv", np.concatenate([u[: int((f >= 0).sum())] for u, f in zip(z[k + ".UV"], F)]).astype(np.float32).ravel()); bm = bmesh.new(); bm.from_mesh(o.data); lay = bm.verts.layers.float.new("pin")
    for v, w in zip(bm.verts, pin): v[lay] = w
    for _ in range(int(cfg["fine"])): bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    bm.verts.ensure_lookup_table(); w = [v[lay] for v in bm.verts]; bm.to_mesh(o.data); bm.free(); g = o.vertex_groups.new(name="pin")
    for i, x in enumerate(w):
        if x > 0: g.add([i], x, "REPLACE")
    c = o.modifiers.new("cloth", "CLOTH"); s, q = c.settings, c.collision_settings; s.quality = 7; s.mass = cfg["mass"]; s.air_damping = 2.0; s.tension_stiffness = s.compression_stiffness = cfg["stiff"]; s.shear_stiffness = cfg["stiff"] * 0.4; s.bending_stiffness = cfg["bend"]; s.tension_damping = s.compression_damping = 12; s.bending_damping = 1.0
    s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0; s.shrink_min = -cfg["large"]; q.collision_quality = 3; q.distance_min = 0.0025; q.use_self_collision = False; frames = int(cfg["frames"]); c.point_cache.frame_end = frames; scene.frame_end = frames
    for f in range(1, frames + 1): scene.frame_set(f)
    p = points(o); print(k, len(P), "->", len(p), "moved up to", round(float(np.linalg.norm(p[:n] - P, axis=1).max()), 3)); fine = o.data
    out[k + ".P"] = p[:n]; out[k + ".fine"] = p; out[k + ".fineF"] = np.array([list(f.vertices) for f in fine.polygons]); uv = np.empty(len(fine.loops) * 2, np.float32); fine.uv_layers[0].data.foreach_get("uv", uv); out[k + ".fineUV"] = uv.reshape(-1, 4, 2)
    o.modifiers.remove(c); o.data.vertices.foreach_set("co", p.ravel()); o.data.update(); solid(o, 0.003); scene.frame_set(1)
# Pieces that need fewer faces than their source has: hands and shoes. Their edges stay where they are.
for k in z["thin"]:
    k = str(k); F, uv = z[k + ".F"], z[k + ".UV"]; o = mesh(k, z[k + ".P"], F); o.data.uv_layers.new(name="uv").data.foreach_set("uv", uv.astype(np.float32).ravel()); g = o.vertex_groups.new(name="free")
    for i, x in enumerate(z[k + ".free"]): g.add([i], float(x), "REPLACE")
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = float(z[k + ".ratio"]); m.vertex_group = "free"; m.vertex_group_factor = 1.0; m.use_collapse_triangulate = True; me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); p = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", p)
    q = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", q); out[k + ".P"], out[k + ".F"], out[k + ".UV"] = p.reshape(-1, 3), np.array([list(f.vertices) for f in me.polygons]), q.reshape(-1, 3, 2); print(k, len(F), "faces ->", len(me.polygons), "triangles")
np.savez(dst, **out)
