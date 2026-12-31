"""Builds the phase 0 test room. Run through pipeline/run.sh calibration."""
import math, pathlib, sys
import bmesh, bpy
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pipeline"))
from bl.common import *
from bl.doors import oval_leaf

IN, OUT, GROUND = {"atlas": "interior"}, {"atlas": "exterior"}, {"atlas": "ground"}
W, D, H, T = 2.5, 4.0, 2.6, 0.15                  # half width, depth, height, wall thickness
DOOR = (-1.9, -0.98, 2.05)                        # x0, x1, height
WIN = (0.15, 1.65, 0.9, 2.1)                      # x0, x1, z0, z1
TRIM, WALL = "paint-trim-white", "paint-wall-gray"


def drop_faces(o, test):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if test(f)], context="FACES")
    bm.to_mesh(o.data); bm.free()


def openings(o):
    cut(o, (DOOR[0], -1, -1), (DOOR[1], 1, DOOR[2]))
    cut(o, (WIN[0], -1, WIN[2]), (WIN[1], 1, WIN[3]))


def shell():
    floor = box("floor", (-W, 0, -0.1), (W, D, 0), "floor-oak-golden", bevel=0, **IN)
    ceil = box("ceiling", (-W, 0, H), (W, D, H + 0.1), "paint-ceiling-white", bevel=0, **IN)
    drop_faces(floor, lambda f: f.normal.z < 0.5); drop_faces(ceil, lambda f: f.normal.z > -0.5)
    front = box("wall-front", (-W, -T, 0), (W, 0, H), WALL, bevel=0, **IN)
    openings(front)
    drop_faces(front, lambda f: f.normal.y < 0.5)
    back = box("wall-back", (-W, D, 0), (W, D + T, H), WALL, bevel=0, **IN)
    drop_faces(back, lambda f: f.normal.y > -0.5)
    left = box("wall-left", (-W - T, 0, 0), (-W, D, H), WALL, bevel=0, **IN)
    drop_faces(left, lambda f: f.normal.x < 0.5)
    right = box("wall-right", (W, 0, 0), (W + T, D, H), WALL, bevel=0, **IN)
    drop_faces(right, lambda f: f.normal.x > -0.5)
    # A solid core keeps light from leaking between the inside and outside skins.
    core = box("core", (-W - T + 0.004, -T + 0.004, -0.12), (W + T - 0.004, D + T - 0.004, H + 0.1), WALL, bevel=0)
    cut(core, (-W - 0.002, -0.002, -0.002), (W + 0.002, D + 0.002, H + 0.002))
    openings(core); core["role"] = "blocker"


def boards(name, runs, h, t, mat, **kw):
    return join(name, [box(f"{name}-{i}", a, b, mat, bevel=0.004, **kw) for i, (a, b) in enumerate(runs(h, t))])


def trim():
    def base(h, t):
        yield (-W, 0, 0), (DOOR[0] - 0.09, t, h)
        yield (DOOR[1] + 0.09, 0, 0), (W, t, h)
        yield (-W, D - t, 0), (W, D, h)
        yield (-W, t, 0), (-W + t, D - t, h)
        yield (W - t, t, 0), (W, D - t, h)
    boards("baseboard", base, 0.135, 0.016, TRIM, **IN)

    def casing(name, x0, x1, z0, z1, y0, y1, w, atlas, sill):
        parts = [((x0 - w, y0, z0 - (0 if not sill else 0.0)), (x0, y1, z1)), ((x1, y0, z0), (x1 + w, y1, z1)),
                 ((x0 - w, y0, z1), (x1 + w, y1, z1 + w))]
        if sill:
            parts.append(((x0 - w - 0.02, min(y0, y1), z0 - 0.03), (x1 + w + 0.02, max(y0, y1) + (0.035 if y1 > 0 else 0), z0)))
        join(name, [box(name, a, b, TRIM, bevel=0.004, **atlas) for a, b in parts])
    casing("casing-door-in", *DOOR[:2], 0, DOOR[2], 0, 0.02, 0.09, IN, False)
    casing("casing-window-in", *WIN, 0, 0.02, 0.09, IN, True)
    casing("casing-door-out", *DOOR[:2], -0.02, DOOR[2], -T - 0.045, -T - 0.002, 0.1, OUT, False)
    casing("casing-window-out", *WIN, -T - 0.045, -T - 0.002, 0.1, OUT, True)

    def jamb(name, x0, x1, z0, z1, bottom, stop):
        t = 0.018
        p = [((x0, -T - 0.03, z0), (x0 + t, 0.004, z1)), ((x1 - t, -T - 0.03, z0), (x1, 0.004, z1)),
             ((x0 + t, -T - 0.03, z1 - t), (x1 - t, 0.004, z1))]
        if bottom:
            p.append(((x0 + t, -T - 0.03, z0), (x1 - t, 0.004, z0 + t)))
        if stop:
            p += [((x0 + t, -0.075, z0), (x0 + t + 0.012, -0.0455, z1 - t)), ((x1 - t - 0.012, -0.075, z0), (x1 - t, -0.0455, z1 - t)),
                  ((x0 + t, -0.075, z1 - t - 0.012), (x1 - t, -0.0455, z1 - t))]
        if stop:      # split under the stop, so light maps never blend outdoors with indoors
            p = [q for a, b in p[:3] for q in ((a, (b[0], -0.06, b[2])), ((a[0], -0.06, a[2]), b))] + p[3:]
        join(name, [box(name, a, b, TRIM, bevel=0.002, **IN) for a, b in p])
    jamb("jamb-door", *DOOR[:2], 0, DOOR[2], False, True)
    x0, x1, z1, t, y0, y1 = DOOR[0] + 0.018, DOOR[1] - 0.018, DOOR[2] - 0.018, 0.0125, -0.0465, -0.0442
    join("weatherstrip", [box("weatherstrip", a, b, "rubber-black", bevel=0, **IN) for a, b in (
        ((x0, y0, 0.012), (x0 + t, y1, z1)), ((x1 - t, y0, 0.012), (x1, y1, z1)), ((x0 + t, y0, z1 - t), (x1 - t, y1, z1)))])
    jamb("jamb-window", *WIN, True, False)
    box("threshold", (DOOR[0], -T - 0.05, -0.02), (DOOR[1], 0.0, 0.012), "wood-oak", bevel=0.005, **IN)


def window():
    x0, x1, z0, z1 = WIN[0] + 0.018, WIN[1] - 0.018, WIN[2] + 0.018, WIN[3] - 0.018
    mid, parts, r = (z0 + z1) / 2, [], 0.042
    for y, a, b in ((-0.10, mid - 0.018, z1), (-0.065, z0, mid + 0.018)):
        parts += [((x0, y, a), (x0 + r, y + 0.034, b)), ((x1 - r, y, a), (x1, y + 0.034, b)),
                  ((x0 + r, y, a), (x1 - r, y + 0.034, a + r)), ((x0 + r, y, b - r), (x1 - r, y + 0.034, b))]
        for k in (1, 2):
            c = x0 + r + (x1 - x0 - 2 * r) * k / 3
            parts.append(((c - 0.009, y + 0.006, a + r), (c + 0.009, y + 0.028, b - r)))
        g = box(f"glass-{y}", (x0 + r, y + 0.0165, a + r), (x1 - r, y + 0.0175, b - r), "glass-clear", bevel=0, role="glass")
        drop_faces(g, lambda f: f.normal.y > -0.5)
        g.visible_shadow = False
    join("sash", [box("sash", a, b, TRIM, bevel=0.003, **IN) for a, b in parts])


def exterior():
    lap, zs = 0.115, []
    bm = bmesh.new()
    sides = [((-W - T, -T), (W + T, -T)), ((W + T, -T), (W + T, D + T)), ((W + T, D + T), (-W - T, D + T)), ((-W - T, D + T), (-W - T, -T))]
    for (ax, ay), (bx, by) in sides:
        d = Vector((bx - ax, by - ay, 0)).normalized(); n = Vector((d.y, -d.x, 0))
        z = -0.12
        while z < H + 0.1:
            top = min(z + lap, H + 0.1)
            a, b = Vector((ax, ay, 0)) - d * 0.0, Vector((bx, by, 0))
            lip, flat = n * 0.016, n * 0.004
            v = [bm.verts.new(p) for p in (a + lip + Vector((0, 0, z)), b + lip + Vector((0, 0, z)),
                                           b + flat + Vector((0, 0, top)), a + flat + Vector((0, 0, top)))]
            bm.faces.new(v)
            w = [bm.verts.new(p) for p in (a + Vector((0, 0, z)), b + Vector((0, 0, z)), b + lip + Vector((0, 0, z)), a + lip + Vector((0, 0, z)))]
            bm.faces.new(w)
            z += lap
    # Openings: clip boards on the front with planes, then drop what is inside.
    for (x0, x1, z0, z1) in ((DOOR[0] - 0.05, DOOR[1] + 0.05, -1, DOOR[2] + 0.05), (WIN[0] - 0.05, WIN[1] + 0.05, WIN[2] - 0.02, WIN[3] + 0.05)):
        for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)), ((0, 0, z1), (0, 0, 1))):
            front = [f for f in bm.faces if f.calc_center_median().y < -T + 0.001]
            geom = front + list({e for f in front for e in f.edges}) + list({v for f in front for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
        kill = [f for f in bm.faces if f.calc_center_median().y < -T + 0.001 and x0 < f.calc_center_median().x < x1 and z0 < f.calc_center_median().z < z1]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
    me = bpy.data.meshes.new("siding"); bm.to_mesh(me); bm.free()
    add("siding", me, "siding-white", **OUT)
    for i, (x, y) in enumerate(((-W - T, -T), (W + T, -T), (W + T, D + T), (-W - T, D + T))):
        box(f"corner-{i}", (x - 0.05, y - 0.05, -0.12), (x + 0.05, y + 0.05, H + 0.1), TRIM, bevel=0.004, **OUT)
    box("roof", (-W - T - 0.4, -T - 0.4, H + 0.1), (W + T + 0.4, D + T + 0.4, H + 0.28), TRIM, bevel=0.006, **OUT)

    g = box("ground", (-20, -22, -0.3), (20, 18, -0.12), "ground-lawn", bevel=0, **GROUND)
    drop_faces(g, lambda f: f.normal.z < 0.5)
    b = box("bed", (-0.62, -3.0, -0.2), (3.25, -T - 0.03, -0.085), "soil-mulch", bevel=0.02, **GROUND)
    drop_faces(b, lambda f: f.normal.z < 0.05)
    box("path", (-2.0, -9.0, -0.2), (-0.88, -T - 0.05, -0.09), "pavers-gray", bevel=0.01, **OUT)


def door():
    w, h, t = DOOR[1] - DOOR[0] - 0.042, DOOR[2] - 0.03, 0.044
    leaf = oval_leaf("door-leaf", w, h, t)
    for i, hz in enumerate((0.18, 1.0, 1.82)):
        b = lathe(f"hinge-{i}", [(0, 0.05), (0.007, 0.05), (0.007, -0.05), (0, -0.05)], "metal-black", segments=16, role="dynamic")
        b.location = (-0.006, t + 0.004, hz); b.parent = leaf
    # It turns on its hinges, at the inside face.
    leaf.location = (DOOR[0] + 0.021, 0, 0.014); shift = Matrix.Translation((0, -t, 0)); leaf.data.transform(shift)
    for c in leaf.children:
        if c.name.startswith(("hinge", "handle")): c.location.y -= t
        else: c.data.transform(shift)


def furniture():
    x0, x1, y0, y1, h = -0.75, 1.15, 3.55, 3.95, 0.80
    parts = [((x0, y0, h - 0.035), (x1, y1, h))]
    parts += [((x, y, 0), (x + 0.05, y + 0.05, h - 0.035)) for x in (x0 + 0.03, x1 - 0.08) for y in (y0 + 0.02, y1 - 0.07)]
    parts += [((x0 + 0.08, y0 + 0.03, h - 0.115), (x1 - 0.08, y0 + 0.05, h - 0.035)), ((x0 + 0.04, y0 + 0.03, 0.16), (x1 - 0.04, y1 - 0.03, 0.185))]
    join("console", [box("console", a, b, "wood-walnut", bevel=0.004, **IN) for a, b in parts])
    for i, (m, x) in enumerate((("test-gray", 0.18), ("test-white", 0.48), ("test-chrome", 0.78))):
        s = lathe(f"ball-{m}", [(0.11 * math.sin(a), -0.11 * math.cos(a)) for a in (k * math.pi / 24 for k in range(25))], m, role="dynamic")
        s.location = (x, 3.75, h + 0.11)
    # Table lamp: ceramic base, linen shade, bulb.
    lx, ly = -0.42, 3.75
    move(lathe("lamp-base", [(0, 0), (0.075, 0), (0.078, 0.012), (0.05, 0.02), (0.062, 0.06), (0.088, 0.12), (0.085, 0.17), (0.05, 0.225), (0.018, 0.25), (0.012, 0.27), (0.012, 0.36), (0, 0.36)], "ceramic-navy", role="dynamic"), (lx, ly, h))
    shade = [(0.165, 0.27), (0.125, 0.50)]
    s = lathe("lamp-shade", shade + [(0.1235, 0.50), (0.1635, 0.27), (0.165, 0.27)], "shade-linen", segments=64, **IN); move(s, (lx, ly, h))
    b = lathe("bulb-table", [(0.03 * math.sin(a), 0.385 - 0.03 * math.cos(a)) for a in (k * math.pi / 12 for k in range(13))], "bulb-warm", segments=24, role="light"); move(b, (lx, ly, h)); b["lamp"] = "table"
    # Ceiling light.
    move(lathe("ceiling-ring", [(0, 0), (0.185, 0), (0.19, -0.012), (0.185, -0.035), (0.17, -0.035), (0.17, -0.01)], "metal-nickel", role="dynamic"), (0, 2, H))
    c = lathe("dome", [(0.17, -0.02), (0.16, -0.05), (0.13, -0.08), (0.08, -0.102), (0.03, -0.111), (0, -0.112)], "glass-opal", role="light"); move(c, (0, 2, H)); c["lamp"] = "ceiling"
    # Bench with a soft cushion.
    for y in (1.0, 2.35):
        box(f"bench-leg-{y}", (-2.42, y, 0), (-2.05, y + 0.05, 0.36), "wood-oak", **IN)
    box("bench-top", (-2.45, 0.92, 0.36), (-2.02, 2.48, 0.40), "wood-oak", bevel=0.006, **IN)
    cush = box("cushion", (-2.44, 0.95, 0.40), (-2.03, 2.45, 0.49), "linen", bevel=0, **IN)
    m = cush.modifiers.new("s", "SUBSURF"); m.subdivision_type = "SIMPLE"; m.levels = 5
    apply(cush)
    for v in cush.data.vertices:
        u, w = (v.co.x + 2.235) / 0.205, (v.co.y - 1.7) / 0.75
        edge = (1 - abs(u) ** 6) * (1 - abs(w) ** 18)
        v.co.z = 0.445 + (v.co.z - 0.445) * (0.25 + 0.75 * max(edge, 0) ** 0.45) + 0.008 * math.sin(w * 7) * math.cos(u * 2) * edge
        v.co.x = -2.235 + (v.co.x + 2.235) * (1 - 0.05 * (1 - max(edge, 0)))
    smooth(cush, 60)
    # Mirror.
    y0, y1, z0, z1 = 1.55, 2.55, 0.85, 2.05
    f = 0.05
    join("mirror-frame", [box("mf", a, b, "metal-black", bevel=0.005, **IN) for a, b in (
        ((W - 0.03, y0 - f, z0 - f), (W, y0, z1 + f)), ((W - 0.03, y1, z0 - f), (W, y1 + f, z1 + f)),
        ((W - 0.03, y0, z0 - f), (W, y1, z0)), ((W - 0.03, y0, z1), (W, y1, z1 + f)))])
    g = box("mirror", (W - 0.013, y0, z0), (W - 0.01, y1, z1), "mirror-silver", bevel=0, role="mirror")
    drop_faces(g, lambda f: f.normal.x > -0.5)
    # Light switch by the door.
    sx, sz = -0.72, 1.2
    box("switch-plate", (sx - 0.036, 0, sz - 0.058), (sx + 0.036, 0.006, sz + 0.058), "plastic-white", bevel=0.002, **IN)
    t = box("switch-1", (-0.005, -0.004, -0.011), (0.005, 0.016, 0.011), "plastic-white", bevel=0.002, role="dynamic")
    t.location = (sx, 0.006, sz); t.rotation_euler = (math.radians(-22), 0, 0)


ATLASES = {}


def build():
    reset()
    shell(); trim(); window(); exterior(); door(); furniture()
    for o in bpy.data.objects:
        if o.type == "MESH":
            world_uv(o)
    for name, size in json.loads((ROOT / "calibration/scene.json").read_text())["atlases"].items():
        ATLASES[name] = pack_atlas(name, size)


if __name__ == "__main__":
    out = ROOT / "build/calibration"; out.mkdir(parents=True, exist_ok=True)
    build()
    from bl.plants import lawn_map, place
    lawn_map(out, [-20, -22, 20, 18])
    solid = list(bpy.data.objects); place(json.loads((ROOT / "calibration/scene.json").read_text()).get("plants", []))
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "scene.blend"))
    (out / "atlases.json").write_text(json.dumps(ATLASES))
    export_glb(out / "scene.glb", solid)
    cfg = json.loads((ROOT / "calibration/scene.json").read_text()); write_index(out, cfg); (out / "scene.json").write_text(json.dumps(cfg))
    print("objects", len(bpy.data.objects), "triangles", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
