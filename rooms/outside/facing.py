"""Looks at the house from many places outdoors and counts surfaces that show their back, which browsers hide, and gaps where the plain house behind shows.

    .tools/blender/blender -b build/house/outside/room.blend -P rooms/outside/facing.py"""
import json, math, pathlib, random, sys
from collections import Counter
import bpy
from mathutils import Vector
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; rnd = random.Random(1); bad, all_, spot = Counter(), Counter(), {}
for o in bpy.data.objects:
    if o.type != "MESH" or o.get("role") in ("plant", "glass", "light") or "plant" in o.name or "card" in o.name: o.hide_viewport = True
H = json.loads((pathlib.Path(__file__).resolve().parents[2] / "house/house.json").read_text()); v, f = [], []      # windows and doors belong to the rooms: close their openings
for q in H["openings"]:
    if "outside" not in q["rooms"]: continue
    z = H["levels"][q["level"]]["z"]; c = q["center"]; w = q["width"] / 2; a = (w, 0) if q["wall"] in ("front", "back") else (0, w); i = len(v); v += [(c[0] + s * a[0], c[1] + s * a[1], z + h) for s, h in ((-1, q["bottom"]), (1, q["bottom"]), (1, q["top"]), (-1, q["top"]))]; f.append((i, i + 1, i + 2, i + 3))
for x0, x1, y0, y1, za, zb in ((7.2, 8.55, 5.8, 6.95, 3.0, 4.1), (5.5, 6.2, 4.8, 5.85, 5.3, 5.8)): i = len(v); v += [(x0, y0, zb), (x1, y0, zb), (x1, y1, za), (x0, y1, za)]; f.append((i, i + 1, i + 2, i + 3))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "pipeline")); from bl.house import faces      # the plain house: nobody should see it
import numpy as np
T = np.concatenate([faces(k, "") for k in ("outside", "roof")]); keys = {tuple(np.round(t.mean(0), 2)) for t in T}; D = bpy.data.objects["outside-dynamic"].data; back = {p.index for p in D.polygons if tuple(np.round(np.array(p.center), 2)) in keys and D.materials[p.material_index].name == "vinyl-trim-white"}; plain = []
me = bpy.data.meshes.new("closed"); me.from_pydata(v, [], f); shut = bpy.data.objects.new("closed", me); sc.collection.objects.link(shut)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
for k in range(900):
    a = k * 2.39996; q = (k + 0.5) / 900; r = 3 + 9 * q ** 0.5; p = Vector((0.6 + r * 1.15 * math.cos(a), 5.5 + r * math.sin(a), rnd.uniform(0.3, 2.2) if k % 5 else rnd.uniform(5, 9)))
    if (-8.3 < p.x < 9.7 and -0.1 < p.y < 11.3): p = Vector((rnd.uniform(1.4, 5.7), rnd.uniform(11, 14.6), rnd.uniform(0.3, 1.9))) if k % 2 else Vector((rnd.uniform(-1.3, 1.3), rnd.uniform(-1.8, -0.4), rnd.uniform(0.1, 2.0)))
    for _ in range(260):
        t = Vector((rnd.uniform(-8.4, 10.6), rnd.uniform(-2, 15), rnd.uniform(-0.4, 6.5))); d = (t - p).normalized(); ok, at, n, i, o, _ = sc.ray_cast(dg, p, d, distance=25)
        if not ok or o.name == "closed": continue
        if o.name == "outside-dynamic" and i in back:
            if n.dot(d) < 0: plain.append([round(c, 2) for c in at])
            continue
        m = o.material_slots[o.data.polygons[i].material_index].name; key = (o.name[-34:], m); all_[key] += 1
        if n.dot(d) > 0.02: bad[key] += 1; spot.setdefault(key, []).append([round(c, 2) for c in at])
print(f"the plain house shows {len(plain)} times:", plain[:: max(1, len(plain) // 40)]); print(f"facing: {sum(all_.values())} looks, {sum(bad.values())} at the back of a surface")
for k, v in bad.most_common(20): print(f"  {v:5} of {all_[k]:6}  {k[0]:34} {k[1]:30} {spot[k][:: max(1, len(spot[k]) // 6)][:7]}")
