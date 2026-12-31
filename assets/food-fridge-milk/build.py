"""Half gallon of milk in a gable-top carton with a blue cap."""
from groceries import *


def build():
    a, z1, zr, zt = 0.046, 0.180, 0.2135, 0.2310; W = "paint-trim-white"; P = [picture("milk", [(-a, -a, 0), (a, -a, 0), (a, -a, z1), (-a, -a, z1)]), picture("milk-back", [(a, a, 0), (-a, a, 0), (-a, a, z1), (a, a, z1)]), picture("milk-back", [(a, -a, 0), (a, a, 0), (a, a, z1), (a, -a, z1)]), picture("milk", [(-a, a, 0), (-a, -a, 0), (-a, -a, z1), (-a, a, z1)])]
    f = "paper-carton-white"; e = 0.0011; i = a - 0.030; V = [(-a, -a, z1), (a, -a, z1), (a, a, z1), (-a, a, z1), (-a, -e, zr), (a, -e, zr), (a, e, zr), (-a, e, zr), (i, 0, zr - 0.004), (-i, 0, zr - 0.004)]; me = bpy.data.meshes.new("gable"); me.from_pydata(V, [], [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 8), (1, 8, 5), (2, 6, 8), (3, 0, 9), (0, 4, 9), (3, 9, 7)]); o = add("gable", me, f); world_uv(o); P.append(o)
    P.append(box("fin", (-a, -0.0014, zr - 0.0004), (a, 0.0014, zt), f, bevel=0.0004)); P.append(box("crimp", (-a + 0.001, -0.0018, zr + 0.004), (a - 0.001, 0.0018, zr + 0.0055), f, bevel=0.0003)); P.append(box("crimp", (-a + 0.001, -0.0018, zr + 0.009), (a - 0.001, 0.0018, zr + 0.0105), f, bevel=0.0003))
    n = Vector((0, -(zr - z1), a - e)).normalized(); m = Matrix.Translation(Vector((0.0, -a * 0.52, z1 + (zr - z1) * 0.49))) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4(); c = cap(0.0165, 0.0008, 0.0140, "plastic-blue-satin"); r = turn("collar", [(0.0200, 0.0), (0.0198, 0.0009), (0.0150, 0.0011)], "plastic-white", segments=28); hole = turn("hole", [(0.0142, 0.0014), (0.0, 0.0014)], "food-chocolate", segments=20); [q.data.transform(m) for q in (c, r, hole)]; P += [r, hole]; together("milk", P, "dynamic"); together("cap", [c], "dynamic")
