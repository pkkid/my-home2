"""Wrought iron railing: parts for every rail in the house, and a straight sample.

Everything works in the caller's own coordinates (house coordinates, meters, Z up) and returns Blender objects made of
`iron-black-satin`. Join them as you like. The scrolls are curves of changing bend, fitted to the straightened video frames
(D 244.7, D 242, D 294), so they touch their bars, the rail, and each other as the real ones do.

    handrail(points)                          molded cap along a line of points on its TOP center. Corners are mitered
    lower_bar(points)                         flat bar along a line of points on its center
    plain_bar(foot, top)                      12 mm square bar between two points
    post(foot, top_z, plate=True, slope=None) 25 mm square post with a bolted plate. slope: direction of a sloped cap
    heart_panel(path, middle, z, ...)         heart scroll standing on `path`, also a curved one, with its center bar
    half_fan_panel(foot_low, foot_high, ...)  half fan with 4 scrolls for a stair rail
    rail_end(point, direction)                extra handrail points for the bent end at the foot of a stair
    wall_tab(point, direction)                end of a bar that turns up against a wall, with its bolt
    straight_rail(a, b, z)                    the loft's straight rail: wall, 2 bars, heart, 3 bars, heart, 1 bar, post
"""
import math
import numpy as np
from bl.common import *

IRON = "iron-black-satin"
GAP = 0.685                                                # middle of the lower bar to the underside of the handrail
FAN_WIDTH, FAN_SLOPE, HEART_WIDTH, WIDE_WIDTH = 0.645, 0.885, 0.62, 0.97
RAIL_W, RAIL_H = 0.045, 0.020
FLAT, THICK, BAR, POST = 0.012, 0.004, 0.012, 0.025

# Each scroll: start x, y, start direction, length of the straight part, whole length, then the bend (1/m) at even steps along the rest.
SCROLLS = {
    "fan4": [0.51, 0.451, 1.7455, 0.3802, 1.0251, -4.7, -7.86, -9.89, -11.38, -10.53, -13.93, -21.1, -29.32, -38.75],
    "fan3": [0.5099, 0.4511, 2.1836, 0.4112, 1.0384, -11.14, -6.99, -9.36, -11.86, -11.47, -15.13, -21.37, -29.06, -39.82],
    "fan2": [0.51, 0.451, 2.6592, 0.4158, 1.0054, -17.2, -8.13, -7.92, -12.0, -13.29, -15.44, -21.35, -31.02, -41.69],
    "fan1": [0.51, 0.447, 3.1325, 0.3877, 1.0046, -10.6, -7.29, -8.32, -11.19, -13.96, -15.26, -19.52, -30.29, -40.47],
    "heart_in": [0.0087, 0.0073, 1.1849, 0.3873, 0.9659, 7.25, 7.44, 11.93, 15.59, 10.74, 10.52, 19.38, 31.86, 51.14],
    "heart_out": [0.0133, 0.006, 0.7558, 0.3459, 0.9401, 11.4, 4.67, 8.41, 17.07, 13.77, 15.07, 24.51, 30.72, 43.11],
    "heart_s": [0.0332, 0.654, 0.1587, 0.0, 0.5924, 80.8, 53.22, 29.64, 16.19, -0.4, -13.28, -14.05, -12.0, -16.52, -22.35, -23.01, -28.89, -44.31, -60.14],
    "wide_in": [0.008, 0.007, 1.1193, 0.3439, 1.0164, 5.24, 4.57, 7.62, 14.54, 11.77, 10.72, 17.86, 27.41, 44.78],
    "wide_mid": [0.012, 0.006, 0.7031, 0.4013, 1.0615, 5.22, 9.68, 12.25, 9.39, 10.64, 14.9, 15.39, 27.98, 47.65],
    "wide_low": [0.014, 0.004, 0.1523, 0.3629, 1.0646, 8.67, 7.56, 7.95, 8.71, 15.18, 12.33, 14.58, 29.9, 45.71],
    "wide_s": [0.0307, 0.654, -0.1158, 0.0, 0.6345, 83.33, 53.69, 28.43, 17.53, 1.22, -12.91, -14.73, -12.48, -11.65, -14.22, -21.28, -25.14, -33.7, -55.51],
}
# Half of the handrail's cut, from the crown to the middle of the underside: across, and down from the top. Two grooves run along each side.
RAIL_PROFILE = [(0, 0), (4.5, -0.25), (7.2, -1.1), (7.9, -2.3), (9.0, -2.4), (12.6, -2.9), (14.6, -4.0), (15.2, -5.4), (16.4, -5.5), (19.4, -6.6), (21.8, -9.0),
                (22.5, -12.0), (22.5, -16.2), (21.6, -18.0), (18.5, -18.4), (16.0, -20.0)]


def scroll_line(name, step=16.0, off=0.0004):
    """The scroll's center line: points (x, y) and directions, closer together where it bends more: a new one after a turn of `step` degrees, or where the straight piece between two would lie `off` meters beside the curve."""
    x, y, a, straight, length, *bend = SCROLLS[name]; n = 1200; s = np.linspace(0, length, n)
    k = np.where(s < straight, 0, np.interp(s, np.linspace(straight, length, len(bend)), bend)); d = s[1]
    run = lambda v, first: first + np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 * d)])
    h = run(k, a); px, py = run(np.cos(h), x), run(np.sin(h), y); keep, last = [0], h[0]
    for i in range(1, n):
        turn = abs(h[i] - last)
        if turn > math.radians(step) or (s[i] - s[keep[-1]]) * turn / 8 > off or i == n - 1 or (keep == [0] and s[i] >= straight): keep.append(i); last = h[i]
    return [(px[i], py[i], h[i]) for i in keep]


def loops_to_mesh(name, loops, uvs, mat=IRON, angle=30, role="dynamic", ends=True):
    """Skins equal rings of points. uvs: (distance along, list of distances around) in meters."""
    su, sv = material_spec(mat)["size_m"]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); n = len(loops[0])
    rings = [[bm.verts.new(p) for p in ring] for ring in loops]; along, around = uvs
    for i in range(len(rings) - 1):
        for j in range(n):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; f = bm.faces.new([rings[a][b % n] for a, b in q])
            for l, (a, b) in zip(f.loops, q): l[uv].uv = (along[a] / su, around[b] / sv)
    for ring, flip in ((rings[0], True), (rings[-1], False)) if ends else ():
        f = bm.faces.new(ring[::-1] if flip else ring)
        for l in f.loops: l[uv].uv = (0.003 * l.index / su, 0.003 * (l.index % 2) / sv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, angle); return o


def around(profile):
    d = [0]
    for a, b in zip(profile, profile[1:] + profile[:1]): d.append(d[-1] + math.dist(a, b))
    return d


def rect(w, h, c=0.0007):
    """A rectangle with its corners taken off: across, up."""
    w, h = w / 2, h / 2; return [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]


def sweep(name, points, profile, side=None, angle=30, **kw):
    """Moves a flat outline (across, up) along straight pieces and miters every corner. `across` stays level."""
    P = [Vector(p) for p in points]; P = [p for i, p in enumerate(P) if i == 0 or (p - P[i - 1]).length > 1e-5]
    T = [(b - a).normalized() for a, b in zip(P, P[1:])]; sides = []
    for t in T:                                            # a piece that goes straight up keeps the side of its neighbor
        w = Vector((t.y, -t.x, 0)); sides.append(w.normalized() if w.length > 1e-3 else None)
    if side: sides = [Vector(side)] * len(T)
    for i in list(range(len(T))) + list(range(len(T)))[::-1]:
        if sides[i] is None: sides[i] = next((sides[j] for j in (i - 1, i + 1) if 0 <= j < len(T) and sides[j]), None)
    main = max(range(len(T)), key=lambda k: (P[k + 1] - P[k]).length)   # a piece that folds back keeps its left and right from the longest piece
    for i, j in [(i, i - 1) for i in range(main + 1, len(T))] + [(i, i + 1) for i in range(main - 1, -1, -1)]:
        if sides[i].dot(sides[j]) < -0.9: sides[i] = -sides[i]
    loops, along = [], [0.0]
    for i, p in enumerate(P):
        parts = [j for j in (i - 1, i) if 0 <= j < len(T)]; cutdir = sum((T[j] for j in parts), Vector()).normalized(); ring = []
        for a, b in profile:
            q = Vector()
            for j in parts:
                v = sides[j] * a + sides[j].cross(T[j]) * b; q += p + v - T[j] * (v.dot(cutdir) / T[j].dot(cutdir))
            ring.append(q / len(parts))
        loops.append(ring)
        if i: along.append(along[-1] + (p - P[i - 1]).length)
    return loops_to_mesh(name, loops, (along, around(profile)), angle=angle, **kw)


def handrail(points, name="handrail", side=None):
    """Molded cap, 45 x 20 mm. `points` run along the middle of its top."""
    half = [(a / 1000, b / 1000) for a, b in RAIL_PROFILE]; return sweep(name, points, half + [(-a, b) for a, b in half[:0:-1]], side=side, angle=24, role="shell")


def lower_bar(points, name="lower-bar", width=POST, height=0.009):
    """Flat bar lying on its side. `points` run along its middle."""
    return sweep(name, points, rect(width, height), role="shell")


def plain_bar(foot, top, name="bar", size=BAR, across=(1, 0, 0)):
    """Square bar. `across`: level direction of the rail, so that the faces line up with it."""
    a = Vector((across[0], across[1], 0)).normalized(); return sweep(name, [foot, top], rect(size, size, 0.0009), side=a)


def post(foot, top_z, name="post", plate=True, across=(1, 0, 0), slope=None):
    """25 mm square post from the floor or cap at `foot` up to top_z, on a 90 mm plate with four bolts.
    `slope`: a direction (x, y, z) running up the cap, when the plate lies on a sloped one."""
    a = Vector((across[0], across[1], 0)).normalized(); f = Vector(foot); parts = [plain_bar(f + Vector((0, 0, -0.02 if slope else 0.003)), (f.x, f.y, top_z), name, POST, a)]
    if plate:
        x = Vector(slope).normalized() if slope else a; y = Vector((-a.y, a.x, 0)); turn = Matrix((x, y, x.cross(y))).transposed().to_4x4(); half = 0.045
        p = [box("plate", (-half, -half, 0), (half, half, 0.006), IRON, bevel=0.0012, role="dynamic")]
        for sx in (-1, 1):
            for sy in (-1, 1):
                b = lathe("bolt", [(0.0078, 0), (0.0078, 0.0009), (0.0058, 0.0011), (0.0058, 0.0040), (0.0050, 0.0048), (0, 0.0050)], IRON, segments=12, role="dynamic")
                b.location = (sx * 0.032, sy * 0.032, 0.006); apply_transform(b); smooth(b, 25); p.append(b)
        w = bead(Vector((0, 0, 0.006)), 0.0165, 0.006, square=True); p.append(w)
        for o in p: o.data.transform(turn); o.data.transform(Matrix.Translation(f)); o.data.update()
        parts += p
    return join(name, parts)


def bead(at, r=0.0055, h=None, square=False):
    """A small lump of weld."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); h = h or r
    for v in bm.verts:
        c = v.co
        if square: m = max(abs(c.x), abs(c.y), 1e-6); k = math.hypot(c.x, c.y) / m; c.x *= k; c.y *= k
        v.co = Vector((c.x * r, c.y * r, c.z * h)) + Vector(at)
    me = bpy.data.meshes.new("weld"); bm.to_mesh(me); bm.free(); o = add("weld", me, IRON, role="dynamic"); smooth(o, 80); return o


class Path:
    """A line on the floor, straight or curved, addressed by the distance along it."""
    def __init__(self, points, smooth_turns=True):
        P = [Vector((p[0], p[1])) for p in points]
        if smooth_turns and len(P) > 2:                    # a soft curve through the measured points
            fine = []
            for i in range(len(P) - 1):
                a, b, c, d = P[i - 1] if i else 2 * P[0] - P[1], P[i], P[i + 1], P[i + 2] if i + 2 < len(P) else 2 * P[-1] - P[-2]
                for k in range(12): t = k / 12; fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            P = fine + [P[-1]]
            for _ in range(60): P = [P[0]] + [(P[i - 1] + 2 * P[i] + P[i + 1]) / 4 for i in range(1, len(P) - 1)] + [P[-1]]
        self.P = P; self.S = [0.0]
        for a, b in zip(P, P[1:]): self.S.append(self.S[-1] + (b - a).length)
        self.length = self.S[-1]

    def at(self, s):
        """The point there and the direction of the line."""
        i = next((i for i in range(len(self.S) - 2) if self.S[i + 1] >= s), len(self.S) - 2); t = (s - self.S[i]) / (self.S[i + 1] - self.S[i])
        def d(j): j = min(max(j, 0), len(self.P) - 2); return (self.P[j + 1] - self.P[j]).normalized()
        turn = ((d(i - 1) + d(i)) * (1 - t) + (d(i) + d(i + 1)) * t).normalized(); return self.P[i].lerp(self.P[i + 1], t), turn

    def points(self, z, a=0.0, b=None, every=0.05):
        """Points along it at height z, for handrail() and lower_bar()."""
        b = self.length if b is None else b; n = 1 if len(self.P) == 2 else max(1, round((b - a) / every)); return [(*self.at(a + (b - a) * i / n)[0], z) for i in range(n + 1)]


def scroll(name, place, mirror=1, scale=(1, 1)):
    """Bends one flat bar. place(u, v, w) gives the point u along the rail, v up, w out of its plane."""
    line = scroll_line(name); ring = rect(FLAT, THICK, 0.0005); loops, along = [], [0.0]
    for i, (x, y, a) in enumerate(line):
        thin = min(1, 0.35 + 0.65 * (len(line) - 1 - i) / 2)       # the tip is hammered a little thinner
        loops.append([place(mirror * scale[0] * (x - math.sin(a) * b * thin), scale[1] * (y + math.cos(a) * b * thin), w) for w, b in ring])
        if i: along.append(along[-1] + math.dist(line[i - 1][:2], (x, y)))
    return loops_to_mesh(name, loops, (along, around(ring)), angle=30)


def heart_panel(path, middle, z, width=HEART_WIDTH, gap=GAP, wide=False, name="heart"):
    """Heart scroll with its square center bar. path: a Path. middle: distance along it. z: middle of the lower bar.
    width: between the plain bars on either side. wide: the loft curve's version, three rods on each side."""
    k = (width / (WIDE_WIDTH if wide else HEART_WIDTH), gap / GAP)
    def place(u, v, w): p, d = path.at(middle + u); return Vector((p.x + d.y * w, p.y - d.x * w, z + v))
    kind = "wide" if wide else "heart"; rods = ("in", "mid", "low", "s") if wide else ("in", "out", "s"); d = path.at(middle)[1]
    parts = [plain_bar(place(0, 0, 0), place(0, gap + 0.002, 0), across=d)] + [scroll(f"{kind}_{r}", place, m, k) for r in rods for m in (1, -1)]
    parts.append(bead(place(0, 0.008, 0), 0.013, 0.007)); parts += contacts([f"{kind}_{r}" for r in rods], place, k, (1, -1)); return join(name, parts)


def contacts(names, place, k, sides):
    """Small welds where neighboring scrolls touch."""
    lines = [np.array([p[:2] for p in scroll_line(n, 5, 1)]) for n in names]; out = []
    for i, a in enumerate(lines):
        for b in lines[i + 1:]:
            a2, b2 = a[2:], b[2:]; D = np.linalg.norm(a2[:, None] - b2[None], axis=2); m, n = np.unravel_index(D.argmin(), D.shape)
            if D[m, n] < 0.009: c = (a2[m] + b2[n]) / 2; out += [bead(place(s * k[0] * c[0], k[1] * c[1], 0), 0.0042, 0.0052) for s in sides]
    return out


def half_fan_panel(foot_low, foot_high, gap=GAP, name="half-fan"):
    """Half fan with 4 scrolls. foot_low, foot_high: where the two bars that enclose it cross the middle of the lower bar, low end first.
    The rods start near the high end and open toward the low end. The real one is 0.645 wide on a slope of 0.885."""
    a, b = Vector(foot_low), Vector(foot_high); run = Vector((b.x - a.x, b.y - a.y, 0)); w = run.length; d = run / w; slope = (b.z - a.z) / w; k = (w / FAN_WIDTH, gap / GAP); out = Vector((d.y, -d.x, 0))
    def place(u, v, t): return a + d * u + out * t + Vector((0, 0, v - FAN_SLOPE * u / k[0] * k[1] + slope * u))
    names = ["fan4", "fan3", "fan2", "fan1"]
    return join(name, [scroll(n, place, 1, k) for n in names] + [bead(place(0.51 * k[0], 0.455 * k[1], 0), 0.012, 0.008)] + contacts(names, place, k, (1,)))


def rail_end(point, direction, past=0.05, drop=0.15):
    """The bent end below the lowest post. point: rail top above the post. direction: down along the rail. Put these in front of the rail's points, reversed, or
    after them: the rail runs `past` the post, turns down, and comes back to it."""
    p, d = Vector(point), Vector(direction).normalized(); flat = Vector((d.x, d.y, 0)).normalized(); end = p + d * past; return [end, p + flat * 0.031 + Vector((0, 0, d.z * past - drop))]


def wall_tab(point, direction, up=0.065, name="wall-tab"):
    """The end of a lower bar turned up against a wall. point: where the bar meets the wall. direction: toward the wall."""
    p, d = Vector(point), Vector((direction[0], direction[1], 0)).normalized(); side = Vector((d.y, -d.x, 0))
    t = sweep(name, [p - Vector((0, 0, 0.004)) - d * 0.003, p - d * 0.003 + Vector((0, 0, up))], [(a, b) for a, b in rect(POST, 0.006)], side=side)
    b = lathe("bolt", [(0.0058, 0), (0.0058, 0.003), (0.0045, 0.0042), (0, 0.0045)], IRON, segments=12, role="dynamic"); b.rotation_euler = (-d).to_track_quat("Z", "Y").to_euler(); b.location = p - d * 0.006 + Vector((0, 0, up * 0.62)); apply_transform(b)
    return join(name, [t, b])


def straight_rail(a, b, z=0.0, height=0.81, low=0.095, fan_gaps=(0.125, 0.165, 0.165), name="rail"):
    """The loft's straight rail. a: at the wall. b: end post. Bars and hearts share out the length between them."""
    path = Path([a, b]); d = path.at(0)[1]; first, step, last = fan_gaps; heart = (path.length - first - 3 * step - last) / 2; top = z + height; bar_z = z + low; g = height - RAIL_H - low
    s = [first, first + step]; m1 = s[-1] + heart / 2; s += [s[-1] + heart, s[-1] + heart + step, s[-1] + heart + 2 * step]; m2 = s[-1] + heart / 2; s.append(s[-1] + heart)
    at = lambda x, h: Vector((*path.at(x)[0], h)); parts = [handrail([at(0, top), at(path.length + POST / 2 + 0.004, top)]), lower_bar([at(0.004, bar_z), at(path.length, bar_z)])]
    parts += [plain_bar(at(x, bar_z), at(x, top - RAIL_H + 0.002), across=d) for x in s] + [heart_panel(path, m, bar_z, heart, g) for m in (m1, m2)] + [post(at(path.length, z), top - RAIL_H + 0.002, across=d)]
    parts.append(wall_tab(at(0, bar_z), -d, up=0.05)); tab = sweep("rail-tab", [at(0.003, top - 0.012), at(0.003, top - 0.075)], rect(0.03, 0.006), side=(d.y, -d.x, 0)); parts.append(tab)
    return join(name, parts)


def build():
    o = straight_rail((-1.06, 0), (1.015, 0)); o["role"] = "shell"
