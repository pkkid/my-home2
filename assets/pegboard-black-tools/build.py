"""A black slotted pegboard with rounded corners: two short ledges at the top, a long one under the right one, a cup, a tray, and two mesh baskets, hand tools on
hooks, and a long yellow level along its top edge. Origin: the middle of the board, on the wall."""
import sys
from bl.common import *
sys.path.insert(0, str(ROOT / "assets/pegboard-black-tools"))
from tools import *

BX, BZ, F = 0.380, 0.2775, -0.0240                              # half width and height of the board, its front face
WIRE = "metal-black-powder"


def hook(x, z, reach=0.024):
    """A bent wire that sits in a slot."""
    return [box("clip", (x - 0.0032, F - 0.0024, z - 0.010), (x + 0.0032, F + 0.001, z + 0.012), K, bevel=0.0010), rod("hook", round_corners([(x, F - 0.001, z + 0.001), (x, F - reach, z + 0.001), (x, F - reach - 0.003, z + 0.009)], 0.004, 3), 0.0019, WIRE, segments=8)]


def ledge(x0, x1, z, depth):
    """A thin metal shelf with a slanted wire at each end."""
    o = [box("ledge", (x0, F - depth, z - 0.0022), (x1, F - 0.0004, z), WIRE, bevel=0.0007), box("lip", (x0, F - depth, z - 0.0020), (x1, F - depth + 0.0018, z + 0.0085), WIRE, bevel=0.0006)]
    for x in (x0 + 0.0014, x1 - 0.0014): o.append(rod("stay", round_corners([(x, F - depth + 0.0012, z + 0.007), (x, F - 0.004, z + 0.052), (x, F - 0.001, z + 0.052)], 0.004, 3), 0.0016, WIRE, segments=6))
    return o


def tray(x0, x1, z0, z1, depth, r=0.014, t=0.0022):
    pts = rounded([(x0, F - depth), (x1, F - depth), (x1, F - 0.0008), (x0, F - 0.0008)], [r, r, 0.004, 0.004], 5); c = Vector(((x0 + x1) / 2, F - depth / 2)); at = lambda e, z: [(p[0] - math.copysign(min(e, abs(p[0] - c.x)), p[0] - c.x), p[1] - math.copysign(min(e, abs(p[1] - c.y)), p[1] - c.y), z) for p in pts]
    o = loft("tray", [at(0.002, z0), at(0, z0 + 0.002), at(0, z1 - 0.001), at(0.0007, z1), at(t - 0.0007, z1), at(t, z1 - 0.001), at(t, z0 + t), at(t + 0.003, z0 + t)], K, angle=35); world_uv(o); return o


def basket(x0, x1, z0, z1, depth, r, taper=0.0, step=0.0068):
    """Woven wire mesh in a black band."""
    c = Vector(((x0 + x1) / 2, F - depth / 2)); n = round((2 * (x1 - x0) + 2 * depth) / step); line = [Vector(p) for p in rounded([(x0, F - depth), (x1, F - depth), (x1, F - 0.001), (x0, F - 0.001)], r, 6)]; line.append(line[0]); D = [0.0]
    for a, b in zip(line, line[1:]): D.append(D[-1] + (b - a).length)
    def at(s):
        s = s % D[-1]; k = next(i for i in range(len(D) - 1) if s <= D[i + 1]); return line[k].lerp(line[k + 1], (s - D[k]) / max(D[k + 1] - D[k], 1e-9))
    P = [at(D[-1] * i / n) for i in range(n)]; h = z1 - z0 - 0.018; m = max(2, round(h / step)); S = lambda p, z: (lambda k: (c.x + (p.x - c.x) * k, F - 0.001 + (p.y - F + 0.001) * k, z))(1 - taper * (1 - min(1, (z - z0) / (z1 - z0))) ** 2); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); w = 0.0007
    def ribbon(a, b, side, out): a, b, side = Vector(a), Vector(b), Vector(side) * w; bm.faces.new([bm.verts.new(q) for q in (a - side, b - side, b + side, a + side)]); bm.faces.new([bm.verts.new(q + Vector(out) * 0.0004) for q in (a + side, b + side, b - side, a - side)])
    for i in range(n):
        p, q = P[i], P[(i + 1) % n]; t = Vector((q.x - p.x, q.y - p.y, 0)).normalized(); out = Vector((-t.y, t.x, 0)); zs = [z0 + h * j / 3 for j in range(4)]
        for a, b in zip(zs, zs[1:]): ribbon(S(p, a), S(p, b), t, out)
        for j in range(m + 1): z = z0 + h * j / m; ribbon(S(p, z), S(q, z), (0, 0, 1), out)
    for k in range(1, round((x1 - x0) / step)): x = x0 + (x1 - x0) * k / round((x1 - x0) / step); e = 0.004 if min(x - x0, x1 - x) < r else 0; ribbon(S(Vector((x, F - depth + e)), z0), S(Vector((x, F - 0.001)), z0), (1, 0, 0), (0, 0, 1))
    for k in range(1, round(depth / step)): y = F - depth + depth * k / round(depth / step); e = 0.004 if y - F + depth < r else 0; ribbon(S(Vector((x0 + e, y)), z0), S(Vector((x1 - e, y)), z0), (0, 1, 0), (0, 0, 1))
    me = bpy.data.meshes.new("mesh"); bm.to_mesh(me); bm.free(); o = add("mesh", me, WIRE); world_uv(o); band = [[(p.x, p.y, z) for p in P[::2]] for z in (z1 - 0.019, z1)]
    b = [Vector((p.x, p.y)) for p in P]; ring = lambda e, z: [(c.x + (p.x - c.x) * (1 - 2 * e / (x1 - x0)), c.y + (p.y - c.y) * (1 - 2 * e / depth), z) for p in b]; bd = loft("band", [ring(-0.0008, z1 - 0.019), ring(-0.0012, z1 - 0.018), ring(-0.0012, z1 - 0.001), ring(-0.0004, z1), ring(0.0008, z1), ring(0.0012, z1 - 0.001), ring(0.0012, z1 - 0.018), ring(0.0008, z1 - 0.019)], K, angle=40, caps=False); world_uv(bd); return [o, bd]


def build():
    pts = rounded([(-BX, -BZ), (BX, -BZ), (BX, BZ), (-BX, BZ)], 0.014, 6); board_ = slab("board", pts, 0, 0.0055, "pegboard-black-slots", edge=0.0014, steps=2); board_.data.transform(Matrix.Translation((0, F + 0.0055, 0)) @ Matrix.Rotation(math.radians(90), 4, "X")); parts = [board_]
    for x in (-1, 1):
        parts.append(box("rim", (x * BX * 0.997, F + 0.004, -BZ + 0.014), (x * (BX - 0.004), -0.0004, BZ - 0.014), K, bevel=0.001)); parts.append(box("rim", (-BX + 0.014, F + 0.004, x * BZ * 0.996), (BX - 0.014, -0.0004, x * (BZ - 0.004)), K, bevel=0.001))
        for z in (-0.225, 0.225): parts.append(place(lathe("peg", [(0.0064, 0), (0.0064, 0.0010), (0.0052, 0.0022), (0, 0.0026)], "plastic-white", segments=18), (x * 0.340, F, z), (0, -1, 0)))
    parts += ledge(-0.372, -0.098, 0.176, 0.094) + ledge(-0.026, 0.350, 0.176, 0.094) + ledge(0.004, 0.350, 0.028, 0.070)
    # ---- tools on their hooks
    def hang(tool, x, z, reach=0.024): parts.extend(hook(x, z, reach)); [parts.append(o) or o.data.transform(Matrix.Translation((x, F - 0.0028, z))) for o in tool]
    hang(red_level(), -0.262, 0.098, 0.027); hang(hammer(), -0.193, 0.112, 0.014); parts.extend(hook(-0.180, 0.112, 0.022) + hook(-0.206, 0.112, 0.022)); [parts.extend(hook(-0.128 + q * 0.0235, 0.066, 0.016)) for q in (-1, 1)]; [parts.append(o) or o.data.transform(Matrix.Translation((-0.128, F - 0.0028, 0.080))) for o in scissors()]; hang(flashlight(), -0.055, 0.132, 0.040)
    for (x, z, mat, L, sp, nose, cuff) in ((0.030, -0.062, M, 0.150, 0.023, "nose", None), (0.112, -0.062, "navy", 0.185, 0.026, "cutter", RED), (0.190, -0.062, RED, 0.135, 0.026, "nose", None)):
        for s in (-1, 1): parts.extend(hook(x + s * 0.0125, z - 0.017, 0.015))
        for o in pliers(mat, L, sp, nose, cuff): o.data.transform(Matrix.Translation((x, F - 0.0028, z))); parts.append(o)
    # ---- cup with three screwdrivers, tray and baskets along the lower edge
    parts.append(tray(-0.372, -0.306, -0.125, -0.035, 0.062, 0.008)); r = random.Random(3)
    for i, (c, h) in enumerate((("orange", 0.075), ("red", 0.082), ("orange", 0.068))): o = screwdriver(c, h); o.data.transform(Matrix.Translation((-0.356 + i * 0.017, F - 0.030 - 0.010 * (i % 2), -0.1225)) @ Matrix.Rotation(math.radians(-6 + 5 * i), 4, "Y") @ Matrix.Rotation(math.radians(5), 4, "X")); parts.append(o)
    parts.append(tray(-0.022, 0.262, -0.292, -0.252, 0.082, 0.016)); parts += basket(-0.318, -0.224, -0.388, -0.262, 0.074, 0.012, 0.06) + basket(-0.186, -0.080, -0.318, -0.262, 0.074, 0.016, 0.22)
    # ---- the long level on the top edge
    x0, x1, z0, z1, y1 = -0.325, 0.320, BZ + 0.0002, BZ + 0.0632, -0.0040; y0 = -0.0275; parts.append(box("web", (x0 + 0.002, y0 + 0.007, z0 + 0.002), (x1 - 0.002, y1 - 0.007, z1 - 0.002), YEL, bevel=0)); vx = -0.040
    for a, b in ((z0, z0 + 0.0085), (z1 - 0.0085, z1)): parts.append(box("flange", (x0, y0, a), (x1, y1, b), YEL, bevel=0.0012))
    parts += [box("end", (x - 0.004, y0 - 0.0008, z0 - 0.0001), (x + 0.004, y1 + 0.0008, z1 + 0.0006), M, bevel=0.0016) for x in (x0, x1)]; parts.append(flat(rounded([(vx - 0.036, z0 + 0.012), (vx + 0.036, z0 + 0.012), (vx + 0.036, z1 + 0.0004), (vx - 0.036, z1 + 0.0004)], [0.012, 0.012, 0.002, 0.002], 4), 0.0225, M, y=y1 - 0.0005, edge=0.001)); parts.append(box("window", (vx - 0.0215, y0 - 0.0003, z1 - 0.034), (vx + 0.0215, y0 + 0.002, z1 - 0.008), "plastic-graphite", bevel=0.0008)); parts += vial(vx, z1 - 0.021, 0.038, y0 - 0.0004)
    for x in (x0 + 0.075, x1 - 0.075): c = flat(rounded([(x - 0.030, z0 + 0.018), (x + 0.030, z0 + 0.018), (x + 0.030, z1 - 0.018), (x - 0.030, z1 - 0.018)], 0.012, 5), 0.0125, M, y=y1 - 0.0055, edge=0.0008); parts.append(c)
    fuse("pegboard", parts)
