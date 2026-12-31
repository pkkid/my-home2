"""A small hatchback of no particular make, seen from the yard while it drives by. Front to -Y. Lower body, cabin, and four wheels that turn.
The windows are dark and closed, so nobody can be seen inside. The plates are blank."""
import sys
from bl.common import *
from mathutils.bvhtree import BVHTree

PAINT, GLASS, BLACK, SATIN, RUB, RIM, LENS, RED, WHITE = "paint-car-blue", "glass-car-dark", "plastic-black-matte", "plastic-black-satin", "rubber-black", "paint-rim-silver", "lens-car-clear", "lens-car-red", "plastic-white"
TAU, AXLES, R, TRACK = 2 * math.pi, (-1.29, 1.29), 0.318, 0.765
at = lambda t, x: float(np.interp(x, *zip(*t)))
import numpy as np

TOP = [(-2.13, .56), (-2.10, .63), (-2.02, .70), (-1.85, .765), (-1.5, .84), (-1.1, .905), (-.80, .945), (0, .955), (1.2, .985), (1.80, 1.0), (1.98, .985), (2.10, .93), (2.15, .84)]
LOW = [(-2.13, .30), (-2.06, .235), (-1.8, .20), (0, .175), (1.8, .22), (2.05, .29), (2.15, .38)]
WIDE = [(-2.13, .50), (-2.10, .60), (-2.02, .705), (-1.88, .785), (-1.6, .845), (-1.1, .872), (0, .885), (1.1, .880), (1.6, .858), (1.92, .80), (2.06, .735), (2.12, .67), (2.15, .58)]
# Half a section from the middle of the floor over the sill and the shoulder to the middle of the top: how wide, and how high between floor and top
SECTION = [(0, 0), (.62, 0), (.90, .012), (.965, .06), (.985, .17), (.995, .36), (1.0, .53), (.992, .64), (.982, .70), (.965, .80), (.925, .90), (.86, .955), (.74, .985), (.40, 1.0), (0, 1.006)]
YS = [-2.13, -2.10, -2.05, -1.97, -1.88, -1.74, -1.58, -1.40, -1.20, -1.0, -.86, -.70, -.4, -.05, .3, .65, 1.0, 1.25, 1.5, 1.68, 1.82, 1.94, 2.03, 2.10, 2.15]


def skin(name, rows, mats, pick, closed_ends=False, level=1, role="dynamic"):
    """Quads over rows of points, rounded once. pick(j, i): the material between two rows and two points."""
    n, m = len(rows), len(rows[0]); V = [p for r in rows for p in r]; F, K = [], []
    for j in range(n - 1):
        for i in range(m - 1): F.append((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i)); K.append(pick(j, i))
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
    for f, k in zip(F, K):
        if len({tuple(round(c, 5) for c in V[i]) for i in f}) > 2: q = bm.faces.new([vs[i] for i in f]); q.material_index = k
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    if closed_ends: bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mats, role=role)
    if level: q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = level; apply(o)
    smooth(o, 40); return o


def lower():
    rows = []
    for y in YS:
        w, z0, z1 = at(WIDE, y), at(LOW, y), at(TOP, y); half = [(w * a, z0 + (z1 - z0) * b) for a, b in SECTION]; bow = lambda x: -.05 * (1 - (x / .9) ** 2) * (1 if y < -1.9 else 0) + .035 * (1 - (x / .9) ** 2) * (1 if y > 1.95 else 0)
        rows.append([Vector((-x, y + bow(x), z)) for x, z in half] + [Vector((x, y + bow(x), z)) for x, z in half[::-1][1:]])
    for end, way in ((0, -1), (-1, 1)):                              # the front and the back are closed by smaller and smaller copies of the last section
        last = rows[end]; mid = sum((p.z for p in last)) / len(last); more = [[Vector((p.x * k, p.y + way * d, mid + (p.z - mid) * k)) for p in last] for k, d in ((.93, .012), (.70, .020), (.35, .024), (.02, .025))]; rows = more[::-1] + rows if way < 0 else rows + more
    steps = [YS[0]] * 4 + YS + [YS[-1]] * 4; m = len(SECTION); fold = lambda i: i if i < m - 1 else 2 * (m - 1) - 1 - i
    def pick(j, i):
        k = fold(i); y = (steps[j] + steps[j + 1]) / 2
        if k < 3 and -2.1 < y < 2.13: return 1                                          # the floor and the edge of the sills are black
        if y < -1.86 and 7 <= k <= 8: return 2 if y > -2.12 else 0      # headlights around the corner
        if 1.86 < y < 2.13 and 7 <= k <= 9: return 3                        # rear lights
        return 0
    o = skin("body", rows, [PAINT, BLACK, LENS, RED], pick)
    for y in AXLES:                                                 # wheel arches, black inside
        for s in (-1, 1):
            c = lathe("arch", [(0, -.17), (.372, -.17), (.372, .17), (0, .17)], BLACK, segments=48); c.data.transform(Matrix.Translation((s * .80, y, R + .012)) @ Matrix.Rotation(math.pi / 2, 4, "Y")); q = o.modifiers.new("a", "BOOLEAN"); q.operation, q.solver, q.object = "DIFFERENCE", "EXACT", c; q.material_mode = "TRANSFER"; apply(o); bpy.data.objects.remove(c)
    smooth(o, 32); return o


def cabin():
    """Rings around the cabin from the shoulder up to the roof. The posts lean because every ring is shorter than the one below it."""
    H = [-.06, 0, .035, .5, .93, .975, 1.0]; rows = []
    # around half a ring: windshield, front post, front window, middle post, rear window, back post, rear window
    def ring(t, inset=0.0, lift=0.0):
        z = .955 + .425 * t + lift; w = .765 - .205 * max(0, t) ** 1.25 - inset; yf = -.84 + .86 * t + inset * 1.6; yr = 1.90 - .42 * max(0, t) ** 1.3 - inset * 1.3; bow = .10 * (1 - .35 * t)
        a = [0, .3, .6, .85, .955]; front = [(w * k, yf - bow * (1 - k * k) + .02) for k in a]
        yA, yB0, yB1, yC, yD = yf + .13, .36, .43, yr - .30 - .10 * t, yr - .11; s = lambda y: w * (1 - .10 * max(0, (y - .4) / 1.4) ** 2)
        side = [(s(yA) * .995, yA), (s(yA) * 1.0, (yA + yB0) / 2), (s(yB0), yB0), (s(yB1), yB1), (s(yC), (yB1 + yC) / 2), (s(yC) * .997, yC), (s(yD) * .97, yD)]
        back = [(s(yr) * k, yr + .05 * (1 - k * k) - .01) for k in (.85, .6, .3, 0)]; return z, front + side + back
    for t in H: z, h = ring(t); rows.append([Vector((x, y, z)) for x, y in h] + [Vector((-x, y, z)) for x, y in h[::-1][1:-1]] + [Vector((h[0][0], h[0][1], z))])
    for inset, lift in ((.035, .018), (.11, .036), (.24, .050), (.40, .056)): z, h = ring(1.0, inset, lift); rows.append([Vector((x, y, z + .012 * (1 - (y - .6) ** 2 / .9))) for x, y in h] + [Vector((-x, y, z + .012 * (1 - (y - .6) ** 2 / .9))) for x, y in h[::-1][1:-1]] + [Vector((h[0][0], h[0][1], z + .012 * (1 - (h[0][1] - .6) ** 2 / .9)))])
    n = len(rows[0]) - 1; half = n // 2; P = [0, 0, 0, 0, 1, 2, 2, 3, 4, 4, 1, 5, 5, 5, 5]      # 0 windshield, 1 post, 2 front window, 3 middle post, 4 back window, 5 rear window
    def pick(j, i):
        k = P[i if i < half else n - 1 - i]
        if j < 1: return 0
        if j == 1 or j == 4: return 2 if k != 1 else 0                  # black rubber along the glass
        if 2 <= j <= 3: return {0: 1, 1: 0, 2: 1, 3: 2, 4: 1, 5: 1}[k]
        return 0
    return skin("cabin", rows, [PAINT, GLASS, SATIN], pick, closed_ends=True)


def drape(tree, name, points, w, mat, out=.0012, way=None):
    """A thin strip that lies on the body along a line: gaps of doors, moldings. points: (y, z) on the side, or (x, y, z) with way."""
    line = []
    for (a, b) in zip(points, points[1:]):
        n = max(1, round(math.dist(a, b) / .03)); line += [Vector(a).lerp(Vector(b), i / n) for i in range(n)]
    line.append(Vector(points[-1])); hit = []
    for p in line:
        q, nrm, _, _ = tree.ray_cast(p - way * 1.5, way)
        if q: hit.append((q, nrm if nrm.dot(way) < 0 else -nrm))
    V, F = [], []
    for i, (q, nrm) in enumerate(hit):
        d = (hit[min(i + 1, len(hit) - 1)][0] - hit[max(i - 1, 0)][0]).normalized(); s = nrm.cross(d).normalized(); V += [q + s * w / 2 + nrm * out, q - s * w / 2 + nrm * out]
        if i: F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = add(name, me, mat, role="dynamic"); me.update()
    if sum(p.normal.dot(way) for p in me.polygons) > 0: me.flip_normals()
    smooth(o); return o


def patch(tree, name, x0, x1, z0, z1, way, mat, out=.004, nx=14, nz=5, round_=.3):
    """A plate that follows the front or the back of the body: grille, air intake, number plate."""
    V, F = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, v = i / nx * 2 - 1, j / nz * 2 - 1; k = 1 - round_ * .16 * abs(v) ** 3; p = Vector(((x0 + x1) / 2 + (x1 - x0) / 2 * u * k, -way.y * 3, (z0 + z1) / 2 + (z1 - z0) / 2 * v)); q, nrm, _, _ = tree.ray_cast(p, way); V.append(q - way * out if q else Vector((p.x, -way.y * 2, p.z)))
    for j in range(nz):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = add(name, me, mat, role="dynamic"); me.update()
    if sum(p.normal.dot(way) for p in me.polygons) > 0: me.flip_normals()
    smooth(o); return o


def wheel(name, x, y):
    """Around X. The tire with a rounded shoulder, a dished rim with five double spokes, and a dark brake behind them."""
    W, r = .195, .212; s = 1 if x > 0 else -1; half = [(r - .004, W * .40), (r + .006, W * .47), (r + .03, W * .50), (R - .035, W * .49), (R - .012, W * .43), (R - .002, W * .33), (R, W * .12)]; P = [lathe("tire", half + [(q, -z) for q, z in half[::-1]], RUB, segments=44, role="dynamic")]; smooth(P[0], 60)
    for z in (-.045, -.015, .015, .045): P.append(lathe("groove", [(R + .0006, z - .0028), (R + .0006, z + .0028)], BLACK, segments=44, role="dynamic"))
    P.append(lathe("rim", [(r + .004, W * .44), (r + .001, W * .455), (r - .008, W * .44), (r - .014, W * .36), (r - .018, W * .05), (r - .016, -W * .4)], RIM, segments=44, role="dynamic")); P.append(lathe("disc", [(0, W * .02), (.145, W * .02), (.145, -.01)], "steel-brushed-dark", segments=36, role="dynamic")); P.append(lathe("behind", [(0, -.02), (r - .016, -.02)], BLACK, segments=28, role="dynamic"))
    P.append(lathe("hub", [(0, W * .37), (.026, W * .365), (.034, W * .34), (.058, W * .33), (.066, W * .27)], RIM, segments=24, role="dynamic"))
    for k in range(5):
        for e in (-1, 1):
            a = k * TAU / 5; b = box("spoke", (.045, -.0095, -.012), (r - .010, .0095, .012), RIM, bevel=.004, role="dynamic"); b.data.transform(Matrix.Rotation(a + e * .10, 4, "Z") @ Matrix.Translation((0, e * .008, W * .33))); P.append(b)
    o = join(name, P); o.data.transform(Matrix.Rotation(math.pi / 2 * s, 4, "Y")); o.data.update(); o.location = (x, y, R); o["role"] = "dynamic"; return o


def build():
    low, top = lower(), cabin(); dg = bpy.context.evaluated_depsgraph_get(); tl = BVHTree.FromObject(low, dg); P = [low, top]; X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    for s in (-1, 1):
        way = Vector((-s, 0, 0)); on = lambda pts: [(s * .1, y, z) for y, z in pts]
        P += [drape(tl, "gap", on([(-.70, .93), (-.74, .80), (-.72, .50), (-.62, .30), (.30, .27), (.40, .30), (.40, .92)]), .0075, BLACK, way=way), drape(tl, "gap", on([(.40, .30), (.95, .27), (1.0, .42), (1.22, .70), (1.30, .93)]), .0075, BLACK, way=way)]
        P.append(drape(tl, "sill", on([(-.86, .245), (.86, .245)]), .05, SATIN, way=way))
        for y in (.17, 1.05): P.append(box("handle", (s * .868, y - .085, .795), (s * .900, y + .085, .822), PAINT, bevel=.011, role="dynamic"))
        g = box("mirror", (s * .82, -.60, .955), (s * .985, -.47, 1.075), PAINT, bevel=.045, role="dynamic"); q = g.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = 1; apply(g); smooth(g, 60); P += [g, box("foot", (s * .74, -.56, .95), (s * .85, -.50, .985), SATIN, bevel=.008, role="dynamic")]
        P.append(box("lamp", (s * .60 - .045, -2.115, .345), (s * .60 + .045, -2.04, .385), LENS, bevel=.012, role="dynamic"))
    f, b = Y, -Y
    P += [patch(tl, "grille", -.44, .44, .575, .640, f, SATIN), patch(tl, "intake", -.52, .52, .33, .455, f, SATIN), patch(tl, "plate", -.155, .155, .468, .562, f, WHITE, .010, 6, 3, 0), patch(tl, "plate", -.155, .155, .64, .735, b, WHITE, .010, 6, 3, 0), patch(tl, "bumper", -.50, .50, .40, .50, b, SATIN)]
    hatch = [(x, 0, z) for x, z in ((-.60, .97), (-.61, .60), (-.55, .565), (.55, .565), (.61, .60), (.60, .97))]; P.append(drape(tl, "gap", hatch, .0075, BLACK, way=-Y)); hood = [(-.70, -1.0, 0), (-.69, -1.6, 0), (-.60, -1.93, 0), (.60, -1.93, 0), (.69, -1.6, 0), (.70, -1.0, 0)]; P.append(drape(tl, "gap", hood, .0065, BLACK, way=Vector((0, 0, -1))))
    P.append(box("spoiler", (-.44, 1.36, 1.388), (.44, 1.545, 1.410), PAINT, bevel=.009, role="dynamic"))
    for x, y0 in ((-.30, -.86), (.28, -.90)): P.append(tube("wiper", [Vector((x, y0, .985)), Vector((x + .28, y0 + .055, 1.02)), Vector((x + .52, y0 + .12, 1.045))], [.006, .006, .004], BLACK, segments=6, role="dynamic"))
    body = join("car-body", P); body["role"] = "dynamic"; world_uv(body)
    for n, y in zip(("front", "rear"), AXLES):
        for e, x in (("left", TRACK), ("right", -TRACK)): world_uv(wheel(f"car-wheel-{n}-{e}", x, y))
