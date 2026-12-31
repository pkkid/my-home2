"""Finds surfaces that face the wrong way, which browsers hide and light maps leave black.

    pipeline/run.sh <scene> facing          pipeline/run.sh house facing <chunk> ...

Looks around from many places in the room, as a visitor does, and counts what is seen from its back side.
"""
import bpy, json, math, pathlib, random, sys
from collections import Counter
from mathutils import Vector

cfg = json.loads(pathlib.Path(sys.argv[sys.argv.index("--") + 1]).read_text()); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; rnd = random.Random(1); bad, all_ = Counter(), Counter(); spot = {}
for o in bpy.data.objects:
    if o.type == "MESH" and o.get("role") in ("plant", "blocker"): o.hide_viewport = True
dg.update()
for zone in cfg["zones"].values():
    yard = not zone.get("indoor")
    if yard and "plants" not in cfg or not yard and "bounds" not in zone: continue
    lo, hi = ((-17, -15, 0), (17, 27, 0)) if yard else zone["bounds"]
    for _ in range(1500 if yard else 320):
        p = Vector([rnd.uniform(a + 0.15, b - 0.15) for a, b in zip(lo, hi)])
        if yard:                                               # at eye height over the ground, porch, or deck
            ok, at, n, *_ = sc.ray_cast(dg, (p.x, p.y, 12), (0, 0, -1)); p.z = at.z + rnd.uniform(0.6, 1.8)
            if not ok or at.z > 0.1: continue
        seen = []
        for _ in range(400):
            z = rnd.uniform(-1, 1); a = rnd.uniform(0, 2 * math.pi); r = math.sqrt(1 - z * z); d = Vector((r * math.cos(a), r * math.sin(a), z)); ok, at, n, i, o, _ = sc.ray_cast(dg, p, d, distance=25 if yard else 9)
            if not ok or not o or o.get("role") == "glass": continue
            m = o.material_slots[o.data.polygons[i].material_index].name if o.material_slots else ""; seen.append(((o.name, m), n.dot(d) > 0.02, at.copy()))
        if sum(b for _, b, _ in seen) > 0.12 * len(seen): continue      # this place is inside a wall or a sofa
        for k, b, at in seen:
            all_[k] += 1
            if b: bad[k] += 1; spot.setdefault(k, [round(c, 2) for c in at])
print(f"facing: {sum(all_.values())} looks, {sum(bad.values())} at the back of a surface")
for k, v in bad.most_common(25): print(f"  {v:5} of {all_[k]:6}  {k[0]:32} {k[1]:26} for example at {spot[k]}")
