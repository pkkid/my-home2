"""An armful of clothes, crumpled the way they fall: five pieces of cloth dropped one after the other into a tub by Blender's cloth simulation."""
import random
from bl.common import *
from bathkit import *

PIECES = [("cloth-denim-blue", 0.36, 0.30), ("jersey-white", 0.34, 0.32), ("knit-wool-teal", 0.32, 0.28), ("towel-terry-white", 0.34, 0.24), ("cloth-oxford-blue", 0.32, 0.30)]
WIDE, DEEP, HIGH = 0.275, 0.225, 0.160


def collide(o, thick=0.004): m = o.modifiers.new("collision", "COLLISION"); o.collision.thickness_outer = thick; o.collision.thickness_inner = 0.02; o.collision.cloth_friction = 1.5; return m


def build():
    scene = bpy.context.scene; r = random.Random(8); n = 9
    tub = loft("tub", [lay(rrect(WIDE + 0.10 * k, DEEP + 0.10 * k, 0.07, n), z) for k, z in ((0, 0), (0.0, 0.10), (0.05, 0.25), (0.4, 0.6))], "plastic-white", first=True); tub.modifiers.new("s", "SOLIDIFY").thickness = 0.004; collide(tub); all_ = []
    for k, (mat, w, d) in enumerate(PIECES):
        nx, ny = round(w / 0.0125), round(d / 0.0125); turn = r.uniform(0, 6.28); P = []; ph = [r.uniform(0, 6.28) for _ in range(4)]
        for j in range(ny + 1):
            for i in range(nx + 1):      # pushed together before it falls, so that it lands in folds
                u, v = (i / nx - 0.5) * w, (j / ny - 0.5) * d; q = 0.70; x, y = u * q, v * q; z = 0.030 * math.sin(u * 40 + ph[0] + 7 * v) + 0.022 * math.sin(v * 46 + ph[1] - 9 * u); P.append((x * math.cos(turn) - y * math.sin(turn) + r.uniform(-0.001, 0.001) + 0.02 * math.cos(k * 2.4), x * math.sin(turn) + y * math.cos(turn) + 0.02 * math.sin(k * 2.4), 0.12 + 0.035 * k + z))
        F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]; me = bpy.data.meshes.new(f"piece-{k}"); me.from_pydata(P, [], F); uv = me.uv_layers.new(name="UVMap"); size = material_spec(mat).get("size_m", [1, 1])
        for l in me.loops: i = l.vertex_index; uv.data[l.index].uv = ((i % (nx + 1)) / nx * w / size[0] + 0.31 * k, (i // (nx + 1)) / ny * d / size[1])
        o = add(f"piece-{k}", me, mat, role="dynamic"); m = o.modifiers.new("cloth", "CLOTH"); s, c = m.settings, m.collision_settings; s.quality = 8; s.mass = 0.30; s.air_damping = 1.0; s.tension_stiffness = s.compression_stiffness = 12; s.shear_stiffness = 4; s.bending_stiffness = 0.12; s.tension_damping = s.compression_damping = 10; s.bending_damping = 2
        c.use_collision = True; c.distance_min = 0.0035; c.use_self_collision = True; c.self_distance_min = 0.003; c.self_friction = 1; c.collision_quality = 4; m.point_cache.frame_start = 1; m.point_cache.frame_end = 90; scene.frame_start, scene.frame_end = 1, 90
        for f in range(1, 91): scene.frame_set(f); bpy.context.view_layer.update()
        done = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = done; scene.frame_set(1); collide(o); all_.append(o); print("piece", k, "top", round(max(v.co.z for v in done.vertices), 3))
    bpy.data.objects.remove(tub)
    for o in all_:
        o.modifiers.clear(); f = o.modifiers.new("soft", "SMOOTH"); f.factor = 0.5; f.iterations = 5; t = o.modifiers.new("t", "SOLIDIFY"); t.thickness = 0.0030; t.offset = 0; apply(o); smooth(o, 180)
    every = np.array([v.co for o in all_ for v in o.data.vertices]); lo, hi = every.min(0), every.max(0); mid = (lo + hi) / 2; fit = [min(1, w / (h - l)) for w, l, h in zip((WIDE + 0.01, DEEP + 0.01, HIGH), lo, hi)]; print("fell to", (hi - lo).round(3))      # pressed down a little, as by a hand
    for o in all_: o.data.transform(Matrix.Diagonal((*fit, 1)) @ Matrix.Translation((-mid[0], -mid[1], -lo[2])))
    fuse("clothes", all_, "dynamic")
    o = bpy.data.objects["clothes"]; print("size", [round(v, 3) for v in o.dimensions], "low", [round(min(v.co[i] for v in o.data.vertices), 3) for i in range(3)])
