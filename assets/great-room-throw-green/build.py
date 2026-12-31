"""Moss green plush throw laid over the back of the deep cream sofa. The sofa is built for the fall of the cloth and removed again. Origin: like the sofa's, see `FITS`."""
import importlib.util
import numpy as np
from bl.common import *
from mathutils.bvhtree import BVHTree
import cushionkit as soft
from cushionkit import wobble
AT, WIDTH, REAR, FRONT, STEP = .50, .78, .40, .62, .016


def build():
    s = importlib.util.spec_from_file_location("sofa", ROOT / "assets/great-room-sofa-cream/build.py"); sofa = importlib.util.module_from_spec(s); s.loader.exec_module(sofa); sofa.build(); body = join("body", [o for o in bpy.data.objects if o.type == "MESH"]); bm = bmesh.new(); bm.from_mesh(body.data); tree = BVHTree.FromBMesh(bm); bm.free(); G = .012; path = []
    for z in np.arange(.20, .68, .02): h = tree.ray_cast(Vector((AT, 1.5, z)), Vector((0, -1, 0)))[0]; path.append((h.y + G, z))
    for a in range(5, 176, 8): d = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a)))); h = tree.ray_cast(Vector((AT, .30, .60)) + d * 1.5, -d)[0]; path.append((h.y + d.y * G, h.z + G))
    for z in np.arange(.80, .52, -.02):
        h = tree.ray_cast(Vector((AT, -1.5, z)), Vector((0, 1, 0)))[0]
        if h: path.append((h.y - G, z))
    pts = sorted({(round(a, 4), round(b, 4)) for a, b in path}, reverse=True); hull = []
    for q in pts:
        while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (q[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (q[0] - hull[-2][0]) <= 0: hull.pop()
        hull.append(q)
    hull = [(max(p[0] for p in path), .20)] + [q for q in hull if q[1] > .5] + [(-.20, .50), (-.45, .52)]; P = np.array(hull); d_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); top = d_[P[:, 1].argmax()]; print("path", P.round(2).tolist())
    ny, nx = round((REAR + FRONT) / STEP), round(WIDTH / STEP); su, sv = material_spec("plush-green-moss")["size_m"]; V, F, U = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, l = (i / nx - .5) * WIDTH, j / ny * (REAR + FRONT) - REAR; g = min(max(top + l + .16 * x, 0), d_[-1]); y, z = np.interp(g, d_, P[:, 0]), np.interp(g, d_, P[:, 1]); wave = .014 * math.sin(x * 21 + 2 * l) + .008 * math.sin(x * 47 + 1)
            V.append((AT + x * (1 - .10 * abs(l)) - .12 * l, y + (wave + .012) * (1 if l < 0 else -1) * min(1, abs(l) / .2), z + .010 + wobble((x, l, 0), .13, .012, 3) + (.010 + wave * .6) * (abs(l) < .2))); U.append((x / su, l / sv))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + nx + 1, a + nx + 2, a + 1))
    me = bpy.data.meshes.new("throw"); me.from_pydata(V, [], F); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: uv.data[l.index].uv = U[l.vertex_index]
    o = add("throw", me, "plush-green-moss", role="dynamic"); soft.shade(o); soft.collider(body, .008, 70); soft.settle(o, 42, gravity=1, tension=14, bend=1.2, mass=.5, quality=7, colliders=True, self_hit=.005, damping=2.5); bpy.data.objects.remove(body); soft.relax(o, 2)
    m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness = .009; m.offset = 1 if np.median(soft.normals(o)[:, 2]) > 0 else -1; m.use_rim = True; bpy.context.view_layer.objects.active = o; dg = bpy.context.evaluated_depsgraph_get(); new = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = new; soft.shade(o); soft.reduce(o, 7000)
    co = soft.points(o); lo, hi = co.min(0), co.max(0); mid = (lo + hi) / 2; print("FITS sofa at", mid[:2].round(3).tolist(), "underside", lo[2].round(3), "size", (hi - lo).round(3).tolist()); o.data.transform(Matrix.Translation((-mid[0], -mid[1], -lo[2])))
