"""White mailbox post with a pointed finial, a cross arm, a slanted brace, and a plain black box, hollow, whose door faces the street (-Y) and turns down. The origin is the middle of the post on the ground. The flag lies flat, nothing is written on the box."""
from bl.common import *
from porchkit import *

WHITE, BLACK = "enamel-white-outdoor", "metal-black-powder"


def shell_(name, out, inside, y0, y1):
    """A folded sheet that goes around: open at both ends, with a real thickness."""
    bm = bmesh.new(); L = [[bm.verts.new((x, y, z)) for x, z in line] for line, y in ((out, y0), (out, y1), (inside, y1), (inside, y0))]; n = len(out)
    for a, b in zip(L, L[1:] + L[:1]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = finish(name, bm, BLACK, "shell", 30); world_uv(o); return o


def hinge_at(o, at):
    """Moves an object's origin to `at` without moving the object."""
    o.data.transform(o.matrix_basis); o.matrix_basis = Matrix(); o.data.transform(Matrix.Translation(-Vector(at))); o.location = Vector(at); return o


def build():
    w = 0.0508; p = [prism("post", [(0.0, w, w, 0.004), (1.3415, w, w, 0.004)], WHITE), hoop("collar", [(0.0, 1.300), (-0.0035, 1.3035), (-0.0035, 1.3100), (0.0, 1.3135)], w + 0.0004, w + 0.0004, 0.004, WHITE)]
    p.append(prism("cap", [(1.340, w + 0.0060, w + 0.0060, 0.005), (1.342, w + 0.0080, w + 0.0080, 0.006), (1.353, w + 0.0080, w + 0.0080, 0.006), (1.356, w + 0.0050, w + 0.0050, 0.006), (1.374, w - 0.022, w - 0.022, 0.010)], WHITE))
    p.append(turned("finial", [(0.0290, 1.371), (0.0225, 1.377), (0.0195, 1.382), (0.0200, 1.386), (0.0300, 1.391), (0.0310, 1.394), (0.0290, 1.398)] + [tuple(v) for v in bend([(0.0300, 1.400), (0.0405, 1.413), (0.0420, 1.428), (0.0370, 1.447), (0.0270, 1.466), (0.0155, 1.482), (0.0060, 1.494), (0.0015, 1.4995)], 2)] + [(0, 1.5)], WHITE, 36))
    # arm through the post, with a slanted end, and the brace under it
    top = 0.985; f = [(-0.560, top), (0.245, top), (0.245, top - 0.070), (0.232, top - 0.089), (-0.500, top - 0.089), (-0.560, top - 0.052)]; p.append(slab("arm", f, -0.0445, 0.0445, WHITE, (0, 1, 0), 3, bevel=0.004)); p.append(slab("brace", [(-0.0500, 0.610), (-0.0500, 0.715), (-0.250, top - 0.0885), (-0.350, top - 0.0885)], -0.0335, 0.0335, WHITE, (0, -0.67, 0.74), 4, bevel=0.003)); fuse("post", p)
    # the box: a folded body with a round top, seams near its ends, and a door with a rim
    z0, hw, h = top + 0.0200, 0.100, 0.270; y0, y1 = -0.590, -0.075; q = [box("board", (-0.080, y0 + 0.025, top + 0.0002), (0.080, y1 - 0.020, z0 + 0.0005), WHITE, 0.003)]
    def arch(g=0.0, n=14): return [(-hw - g, z0 - g), (hw + g, z0 - g)] + [((hw + g) * math.cos(a), z0 + h - hw + (hw + g) * math.sin(a)) for a in (math.pi * k / n for k in range(n + 1))]
    q += [shell_("body", arch(), arch(-0.0016), y0 + 0.012, y1), extrude("back", arch(0.0002), 0.0030, BLACK, axis="y", at=y1 - 0.0030, bevel=0.0010), extrude("lining", arch(-0.0017), 0.0010, "steel-galvanized", axis="y", at=y1 - 0.0042)]
    q += [extrude("floor", [(-hw + 0.002, z0 + 0.0017), (hw - 0.002, z0 + 0.0017), (hw - 0.002, z0 + 0.0026), (-hw + 0.002, z0 + 0.0026)], y1 - y0 - 0.020, "steel-galvanized", axis="y", at=y0 + 0.013)]
    q += [shell_("band", arch(0.0026), arch(-0.0004), y1 - 0.0165, y1 - 0.0005), shell_("band", arch(0.0022), arch(-0.0004), y0 + 0.020, y0 + 0.034)]
    for x in (-0.072, 0.072): q += [rod("hinge", [(x - 0.012, y0 + 0.004, z0 - 0.0060), (x + 0.012, y0 + 0.004, z0 - 0.0060)], 0.0040, BLACK, 10)]
    # the door turns down around its hinge. Its lip reaches a little into the box
    d = [extrude("door", arch(0.0030), 0.0040, BLACK, axis="y", at=y0 + 0.0065, bevel=0.0012), shell_("lip", arch(-0.0030), arch(-0.0042), y0 + 0.0100, y0 + 0.0220), extrude("dish", [(x * 0.84, z0 + h * 0.5 + (z - z0 - h * 0.5) * 0.88) for x, z in arch()], 0.0030, BLACK, axis="y", at=y0 + 0.0040, bevel=0.0012)]
    Y = y0 + 0.0105; d.append(slab("pull", [(Y - 0.006, z0 + h - 0.040), (Y - 0.012, z0 + h - 0.028), (Y - 0.028, z0 + h - 0.022), (Y - 0.031, z0 + h - 0.026), (Y - 0.020, z0 + h - 0.040), (Y - 0.006, z0 + h - 0.056)], -0.016, 0.016, BLACK, (1, 0, 0), 5, bevel=0.0018))
    o = fuse("door", d); o["role"] = "dynamic"; hinge_at(o, (0, y0 + 0.004, z0 - 0.0060))
    # flag, down: it lies along the right side
    x = hw; zc, yc = z0 + 0.118, y0 + 0.150; red = "plastic-red-gloss"
    q += [place(turned("pivot", [(0.0115, -0.001), (0.0115, 0.0030), (0.0085, 0.0046), (0, 0.0050)], "metal-aluminum-satin", 20), (x, yc, zc), (1, 0, 0)), slab("flag", [(yc - 0.010, zc - 0.007), (yc + 0.165, zc - 0.007), (yc + 0.165, zc - 0.020), (yc + 0.218, zc - 0.020), (yc + 0.222, zc - 0.016), (yc + 0.222, zc + 0.024), (yc + 0.218, zc + 0.028), (yc + 0.165, zc + 0.028), (yc + 0.165, zc + 0.007), (yc - 0.010, zc + 0.007)], x + 0.0030, x + 0.0046, red, (0, 1, 0), 6, bevel=0.0005)]
    fuse("box", q)
