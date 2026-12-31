"""A highball glass, 66 mm wide like a can, and everything that can be in it: three drinks, ice, and what goes on the rim. The page shows what belongs to the drink that was made and lets it sink."""
from barkit import *
from mathutils import noise
R, H, LOW, TOP = 0.0328, 0.142, 0.012, 0.112                  # TOP: how high a full glass is


def ice(at, s, turn_, seed):
    o = box("ice", (-s / 2, -s / 2, -s / 2), (s / 2, s / 2, s / 2), "glass-container", bevel=0.0035, role="glass"); o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(turn_, 4, (0.3, 0.5, 1))); return o


def fruit(name, r, thick, rind, flesh, n=9):
    """A slice of lime or orange lying flat: rind, white pith, and segments that stand a hair proud."""
    p = [turned("rind", [(0, -thick / 2), (r - 0.001, -thick / 2), (r, -thick / 2 + 0.0007), (r, thick / 2 - 0.0007), (r - 0.001, thick / 2), (r * 0.93, thick / 2), (0, thick / 2)], rind, segments=24)]
    for side in (1, -1):
        d = turned("pith", [(0, 0), (r * 0.93, 0)], "paper-white-roll", segments=24); d.data.transform(Matrix.Translation((0, 0, side * (thick / 2 + 0.0002)))); d.data.flip_normals() if (d.data.polygons[0].normal.z > 0) != (side > 0) else None; p.append(d)
        for k in range(n):
            a = k / n * math.tau; h = math.pi / n * 0.84; q = [(r * 0.10 * math.cos(a), r * 0.10 * math.sin(a))] + [(r * f * math.cos(a + h * t), r * f * math.sin(a + h * t)) for f, t in ((0.74, -0.95), (0.83, -0.7), (0.85, 0), (0.83, 0.7), (0.74, 0.95))]
            me = bpy.data.meshes.new("seg"); me.from_pydata([(x, y, side * (thick / 2 + 0.0005)) for x, y in q], [], [tuple(range(6))[::side]]); p.append(add("seg", me, flesh, role="dynamic"))
    return fuse(name, p)


def highball():
    glass = [(0, 0.0100), (R - 0.0040, 0.0112), (R - 0.0022, 0.0145), (R - 0.0018, H - 0.001), (R - 0.0009, H), (R, H - 0.0010), (R, 0.004), (R - 0.0010, 0.0008), (R - 0.0040, 0), (0, 0.0012)]
    o = lathe("glass", glass, "glass-clear", segments=32, role="glass"); smooth(o, 50); r = R - 0.0024
    def drink(name, z0, z1, mat):                              # its origin is at the bottom of the glass, so that it can be made lower
        d = turned(name, [(0, z0), (r - 0.002, z0), (r, z0 + 0.002), (r, z1 - 0.0006), (r - 0.0008, z1), (0, z1)], mat, segments=24, angle=50); d["role"] = "glass"; d.data.transform(Matrix.Translation((0, 0, -LOW))); d.location = (0, 0, LOW); return d
    drink("drink-1", LOW, TOP, "liquid-amber"); drink("drink-2", LOW, TOP, "liquid-lime"); drink("drink-3", LOW, TOP, "liquid-orange"); drink("bottom-3", LOW + 0.0004, LOW + 0.024, "liquid-red")
    # three cubes, one above the other, each turned its own way. Each is its own object because they fall in one by one
    for k, (x, y, z, s, t) in enumerate(((0.004, 0.003, 0.050, 0.0270, 0.3), (-0.003, -0.004, 0.0765, 0.0265, 1.1), (0.002, 0.004, 0.1015, 0.0250, 2.0))): c = ice((0, 0, 0), s, t, k); c.name = f"ice-{k + 1}"; c.location = (x, y, z)
    def rim(o, turn_, down): o.data.transform(Matrix.Rotation(turn_, 4, "Z") @ Matrix.Translation((R - 0.001, 0, H - down)) @ Matrix.Rotation(math.radians(90), 4, "X")); return o
    lime = lambda n: fruit(n, 0.0215, 0.0045, "leaf-gloss-green", "liquid-pulp-lime"); orange = lambda n: fruit(n, 0.0290, 0.0050, "plastic-orange", "juice-orange", 10)
    rim(lime("garnish-1"), 0.9, 0.004)
    g = [rim(lime("l"), 2.2, 0.004)]
    for k, (a, t, l) in enumerate(((0.3, 0.55, 0.040), (1.5, 0.75, 0.034), (2.6, 0.5, 0.044), (3.9, 0.85, 0.032), (5.0, 0.6, 0.038))):      # a sprig of mint
        me = bpy.data.meshes.new("mint"); n = 7; V, F, U = [], [], []
        for i in range(n + 1):
            f = i / n; w = l * 0.30 * math.sin(math.pi * min(1, f * 0.94 + 0.06)) ** 0.8; z = l * f; y = 0.006 * f * f
            for s in (-1, 0, 1): V.append((s * w, y + (0.0022 if s else 0) + 0.0008 * math.sin(i * 2.1 + s), z)); U.append((0.5 + s * 0.45, f))
        for i in range(n): b = i * 3; F += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
        me.from_pydata(V, [], F); uv = me.uv_layers.new(name="UVMap")
        for q in me.loops: uv.data[q.index].uv = U[q.vertex_index]
        o = add("mint", me, "leaf-basil", role="dynamic"); m = o.modifiers.new("t", "SOLIDIFY"); m.thickness = 0.0004; apply(o); smooth(o, 60); o.data.transform(Matrix.Translation((-0.008, 0.006, TOP - 0.010)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-t, 4, "X")); g.append(o)
    fuse("garnish-2", g)
    c = lathe("cherry", [(0, 0), (0.0045, 0.0008), (0.0082, 0.0045), (0.0092, 0.0095), (0.0078, 0.0145), (0.0040, 0.0172), (0, 0.0165)], "food-cherry", segments=18, role="dynamic"); smooth(c, 80); c.data.transform(Matrix.Translation((0.006, -0.012, TOP - 0.006)))
    fuse("garnish-3", [rim(orange("o"), -0.5, 0.006), c, rod("stem", [(0.006, -0.012, TOP + 0.0100), (0.008, -0.014, TOP + 0.024), (0.014, -0.019, TOP + 0.038)], [0.0007, 0.0006, 0.0008], "stem-green", segments=6, role="dynamic")])
    for o in bpy.data.objects:
        if o["role"] == "shell": o["role"] = "dynamic"
