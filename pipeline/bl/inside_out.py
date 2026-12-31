"""Lists shapes that were built inside out. Browsers hide those surfaces and their baked light is black.

    .tools/blender/blender -b <file.blend> -P pipeline/bl/inside_out.py

Closed shapes are certain, and the asset and room builders turn them by themselves. Open ones are suspects: the hollow of a sink looks inward on purpose. facing.py tells what visitors see."""
import bpy, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from collections import Counter
from bl.common import inside_out
found = Counter(); spot = {}
for o in bpy.data.objects:
    if o.type != "MESH" or o.get("role") in ("plant", "blocker", "glass") or not o.data.polygons: continue
    for t, mid, area in inside_out(o): k = (o.name, o.data.materials[o.data.loop_triangles[int(t[0])].material_index].name if o.data.materials else ""); found[k] += 1; spot.setdefault(k, ([round(v, 3) for v in o.matrix_world @ __import__("mathutils").Vector(mid)], round(area, 4)))
print(f"inside out: {sum(found.values())} closed shapes")
for k, n in found.most_common(40): print(f"  {n:5}  {k[0]:44} {k[1]:28} for example at {spot[k][0]}, {spot[k][1]} m2")
