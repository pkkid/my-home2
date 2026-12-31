"""Little figures welded from bolts, nuts, and gears, and painted in one color. Shared by the three frogs on the piano."""
import sys
from bl.common import *
import famkit

PARTS = []; PAINT = [None]


def begin(paint): PARTS.clear(); PAINT[0] = paint


def keep(o, angle=40):
    smooth(o, angle); world_uv(o); PARTS.append(o); return o


def lathe_to(profile, at, way, segments=12, angle=40):
    """A turned part. profile: (radius, height) along the direction it points in."""
    o = lathe("p", profile, PAINT[0], segments=segments, role="dynamic"); d = Vector(way).normalized(); o.data.transform(Matrix.Translation(Vector(at)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); o.data.update(); return keep(o, angle)


def bolt(a, b, r=0.0026, pitch=0.0015, segments=8):
    """A threaded rod."""
    a, b = Vector(a), Vector(b); L = (b - a).length; n = max(2, round(L / pitch)); lathe_to([(0, 0), (r * 0.86, 0)] + [(r * (1.0 if k % 2 else 0.84), L * k / (2 * n)) for k in range(1, 2 * n)] + [(r * 0.86, L), (0, L)], a, b - a, segments, 60)


def rod(points, r=0.0018, corner=0.004, segments=8): return keep(famkit.rod("p", famkit.round_corners(points, corner), r, PAINT[0], segments=segments, role="dynamic"), 60)


def wire(points, r=0.0013, steps=5, segments=8):
    """A bent wire that runs smoothly through all its points."""
    return keep(famkit.rod("p", famkit.smooth_line(points, steps * (len(points) - 1)), r, PAINT[0], segments=segments, role="dynamic"), 60)


def nut(at, way, r=0.0042, h=0.0040):
    e = h * 0.16; lathe_to([(0, -h / 2), (r * 0.86, -h / 2), (r, -h / 2 + e), (r, h / 2 - e), (r * 0.86, h / 2), (0, h / 2)], at, way, 6, 25)


def blob(at, r, squash=(1, 1, 1), seg=12): return keep(famkit.ball(at, r, None, PAINT[0], seg=seg, rings=max(6, seg // 2), squash=squash), 180)


def head(at, way, r, h=0.0030, segments=14):
    """The round head of a screw with its cross."""
    lathe_to([(0, -h * 0.4), (r, -h * 0.4), (r, 0), (r * 0.80, h * 0.55), (r * 0.42, h * 0.8), (r * 0.30, h * 0.35), (0, h * 0.30)], at, way, segments)


def dome(at, way, r, h, thick=0.0012, segments=22):
    """Half a hollow ball, like the end cap of a tank, open at the bottom."""
    n = 7; P = [(r * math.cos(k / n * math.pi / 2), h * math.sin(k / n * math.pi / 2)) for k in range(n)] + [(0, h)]; lathe_to([(0, h - thick)] + [((r - thick) * math.cos(k / n * math.pi / 2), (h - thick) * math.sin(k / n * math.pi / 2)) for k in range(n - 1, -1, -1)] + P, at, way, segments, 40)


def gear(r, h, teeth, tooth, holes, square=0.5, z=0.0, flat=None):
    """A wheel lying down, with teeth around it and holes through it. holes: (x, y, radius) or a list of points. flat: cut straight at this y."""
    c = bpy.data.curves.new("gear", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = h / 2 - 0.0004; c.bevel_depth = 0.0004; c.bevel_resolution = 0; P = []
    for k in range(teeth):
        for f, q in ((0.0, r - tooth), (0.5 - square * 0.42, r - tooth), (0.5 - square * 0.28, r), (0.5 + square * 0.28, r), (0.5 + square * 0.42, r - tooth)): t = 2 * math.pi * (k + f) / teeth; P.append((q * math.cos(t), max(q * math.sin(t), flat) if flat is not None else q * math.sin(t)))
    for line in [P] + [[(x[0] + x[2] * math.cos(2 * math.pi * k / 14), x[1] + x[2] * math.sin(2 * math.pi * k / 14)) for k in range(14)] if isinstance(x, tuple) else x for x in holes]:
        s = c.splines.new("POLY"); s.points.add(len(line) - 1); s.use_cyclic_u = True
        for p, (x, y) in zip(s.points, line): p.co = (x, y, 0, 1)
    q = bpy.data.objects.new("gear", c); bpy.context.scene.collection.objects.link(q); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); bpy.data.objects.remove(q); me.transform(Matrix.Translation((0, 0, z + h / 2))); me.materials.clear()
    o = add("gear", me, PAINT[0], role="dynamic"); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); return keep(o, 30)


def finish(name):
    o = join(name, [p for p in PARTS]); o["role"] = "dynamic"; lo = min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0, 0, -lo))); xs = [v.co.x for v in o.data.vertices]; ys = [v.co.y for v in o.data.vertices]
    o.data.transform(Matrix.Translation((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, 0))); return o
