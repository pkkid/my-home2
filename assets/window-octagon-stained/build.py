"""The octagonal stained glass window of the loft, after the design measured in house/house.json: everything repeats eight times.
Each color is its own object, so that light can take on its color. A clear storm pane sits behind the leaded glass."""
from openkit import *
from bl.doors import came

CZ, HALF, Y = 1.645, 0.25, -0.026                          # middle, half the width of the opening, where the leaded glass sits
TRIM_STEPS = [(0, 0), (0.0100, 0), (0.0115, 0.0015), (0.0115, 0.0065), (0.0085, 0.008), (0.0125, 0.0115), (0.0125, 0.0155), (0.0100, 0.017), (0.0150, 0.021), (0.0175, 0.026), (0.0190, 0.034), (0.0200, 0.050), (0.0200, 0.062), (0.0185, 0.0655), (0.0140, 0.068), (0, 0.068)]


def smooth_line(points, steps=9):
    """A curve through points (Catmull-Rom, ends run on straight)."""
    p = [Vector(q) for q in points]; p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]; out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(steps): t = k / steps; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def turned_by(points, angle): c, s = math.cos(angle), math.sin(angle); return [(x * c - y * s, x * s + y * c) for x, y in points]


def build():
    E = math.pi / 8; mm = 0.001; side = lambda out, across: turned_by([(out * mm, across * mm)], E)[0]           # a point given from a side direction, seen from the corner direction before it (clockwise)
    inner, outer = side(155, -35), side(185, -35)                            # the corners of the violet piece that touch this leaf
    flank = smooth_line([(135 * mm, 0), inner, outer, (230 * mm, 0)]); at_in, at_out = 9, 18                    # upper half of a leaf, from the inner tip out
    leaf = flank + [Vector((v.x, -v.y)) for v in flank[-2:0:-1]]
    notch = side(38, 0); tip = (65 * mm, 0); edge = smooth_line([notch, ((notch[0] + tip[0]) / 2 + 0.0012, (notch[1] + tip[1]) / 2 + 0.0024), tip], 5)
    star = [Vector((0, 0)), *[Vector((v.x, -v.y)) for v in edge], *edge[-2::-1]]
    other = lambda pts: [Vector(q) for q in turned_by([(v.x, -v.y) for v in pts], 2 * E)]                      # the same line on the next leaf, mirrored across the side between them
    violet = [Vector(inner), Vector(outer), *other([Vector(outer), Vector(inner)])]
    petal = [Vector(notch), *edge[1:], *flank[:at_in + 1], *other(flank[:at_in + 1])[::-1], *other(edge[1:])[::-1]]
    c0, c1 = Vector((245 * mm, 0)), Vector((271 * mm, 0)); field = [Vector(outer), *flank[at_out + 1:], c0, *other([c0]), *other(flank[at_out + 1:])[::-1], *other([Vector(outer)])]
    border = [c0, c1, *other([c1]), *other([c0])]
    for name, mat, piece in (("border", "amber", border), ("leaf", "blue", leaf), ("violet", "violet", violet), ("petal", "yellow", petal), ("field", "yellow", field), ("star", "ice", star)):
        bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
        for k in range(8):
            q = turned_by(piece, E + 2 * E * k); vs = [bm.verts.new((x, Y, CZ + z)) for x, z in q]; mid = sum((Vector(p) for p in piece), Vector((0, 0))) / len(piece)
            for t in tessellate_polygon([[Vector((x, z, 0)) for x, z in q]]):
                f = bm.faces.new([vs[i] for i in t]); f.normal_update()
                if f.normal.y > 0: f.normal_flip()
                along = E if name in ("border", "violet") else 0                                               # streaks run along each strip, and every piece is cut from another spot
                for l in f.loops: a, b = turned_by([Vector(piece[vs.index(l.vert)]) - mid], -along)[0]; l[uv].uv = (b / 0.2 + k * 0.37 + 0.11, a / 0.2 + k * 0.61)
        me = bpy.data.meshes.new(f"glass-{name}"); bm.to_mesh(me); bm.free(); o = add(me.name, me, f"glass-stain-{mat}", role="glass"); o.visible_shadow = False
    pane("storm-pane", octagon(0, CZ, HALF - 0.012)(0), 0.020)

    bm = bmesh.new(); place8 = lambda pts, closed, half=0.0014: [came(bm, [(x, CZ + z) for x, z in turned_by(pts, E + 2 * E * k)], closed, Y, half, 0.0026) for k in range(8)]
    place8(leaf, True); place8(edge, False); place8([Vector((v.x, -v.y)) for v in edge], False); place8([Vector((0, 0)), Vector(notch)], False, 0.0016); place8([Vector(tip), Vector((135 * mm, 0))], False); place8([Vector(inner), *other([Vector(inner)])], False)
    place8([Vector(outer), *other([Vector(outer)])], False); place8([Vector((230 * mm, 0)), c1], False); came(bm, [(x, CZ + z) for x, z in octagon(0, 0, 245 * mm * math.cos(E))(0)], True, Y, 0.0015, 0.0026)
    came(bm, [(x, CZ + z) for x, z in octagon(0, 0, HALF - 0.0025)(0)], True, Y, 0.003, 0.0032)
    me = bpy.data.meshes.new("lead"); bm.to_mesh(me); bm.free(); smooth(add("lead", me, "metal-lead-dark", role="dynamic"), 50)
    c = lathe("solder", [(0, 0.0034), (0.002, 0.0031), (0.0036, 0.0018), (0.004, 0)], "metal-lead-dark", segments=16, role="dynamic"); c.rotation_euler = (math.radians(90), 0, 0); c.location = (0, Y, CZ)

    s = octagon(0, CZ, HALF)
    ring("frame-in", s, soft([(0, Y - 0.012), (0.0045, Y - 0.012), (0.0045, Y)], 0.001), VINYL, angle=40)
    ring("frame-out", s, soft([(0.0045, Y), (0.0045, Y + 0.030), (0.014, Y + 0.030), (0.014, WALL + 0.012), (0, WALL + 0.012)], 0.002), VINYL, angle=40)
    casing("casing-frame", s, profile=TRIM_STEPS, width=0.080, closed=True); finish()
