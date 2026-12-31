"""The word Love in small weathered letters with serifs, cut from one 24 mm board and standing on a thin foot."""
from bl.common import *
from tablekit import *


def ring(cx, cy, rx, ry, n=36, a0=0, a1=360): return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (0 if a1 - a0 == 360 else 1))]


def letter(name, loops):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = 0.0105; cu.bevel_depth = 0.0012; cu.bevel_resolution = 1; cu.offset = -0.0012
    for l in loops:
        s = cu.splines.new("POLY"); s.points.add(len(l) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, l): p.co = (q[0], q[1], 0, 1)
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_limit(bm, angle_limit=0.002, verts=bm.verts, edges=bm.edges); bm.to_mesh(me); bm.free(); me.transform(Matrix.Rotation(math.radians(90), 4, "X")); me.materials.clear(); return add(name, me, "wood-gray-weathered", role="dynamic")


def build():
    f = 0.0055                                                 # all stand on a thin strip
    L = [(0.002, 0), (0.076, 0), (0.076, 0.030), (0.068, 0.030), (0.063, 0.016), (0.058, 0.012), (0.034, 0.012), (0.034, 0.076), (0.044, 0.080), (0.044, 0.088), (0.004, 0.088), (0.004, 0.080), (0.015, 0.076), (0.015, 0.012), (0.002, 0.008)]
    o_ = [ring(0.109, 0.029, 0.0310, 0.0300), ring(0.109, 0.029, 0.0135, 0.0205)[::-1]]
    v = [(0.143, 0.058), (0.143, 0.051), (0.148, 0.049), (0.167, 0.000), (0.179, 0.000), (0.198, 0.049), (0.203, 0.051), (0.203, 0.058), (0.1835, 0.058), (0.1835, 0.051), (0.188, 0.049), (0.177, 0.022), (0.164, 0.049), (0.1685, 0.051), (0.1685, 0.058)]
    e = [ring(0.230, 0.029, 0.0300, 0.0300, 34, 0, 318) + ring(0.231, 0.0315, 0.0165, 0.0225, 14, 312, 198) + [(0.2155, 0.0243), (0.2598, 0.0243)], [(0.2150, 0.0335), (0.2160, 0.0400), (0.2200, 0.0470), (0.2300, 0.0510), (0.2380, 0.0470), (0.2420, 0.0400), (0.2430, 0.0335)][::-1]]
    parts = [letter("L", [L]), letter("o", o_), letter("v", [v]), letter("e", e)]; r = random.Random(4)
    for o in parts: o.data.transform(Matrix.Translation((-0.131, 0, f + 0.0008))); grain(o, "x", r.random()); harden(o, 30)
    parts.append(board("foot", (-0.130, -0.015, 0), (0.130, 0.015, f), "wood-gray-weathered", "x", 9, bevel=0.001, role="dynamic")); q = fuse("letters", parts); q["role"] = "dynamic"
