"""Shared kitchen cabinet parts: raised-panel doors, drawer fronts, turned nickel pulls, exposed hinges, boards, granite, and tile.
All kitchen cabinets are made with these, so they look the same everywhere. Fronts face -Y."""
import math
from bl.common import *

PAINT, NICKEL, GRANITE, TILE, KICK = "paint-cabinet-kitchen", "metal-nickel-antique", "granite-gold-speck", "tile-subway-white", "paint-brown-black"
T = 0.019                                                      # thickness of doors and boards


def mesh(name, verts, faces, mat, role="shell", angle=35, hard=True):
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in verts]
    for f in faces: bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role)
    harden(o, angle) if hard else smooth(o, angle); return o


def front(x0, x1, z0, z1, y, profile, mat=PAINT, seed=0):
    """A door or drawer front from nested rectangles. profile: (inset, how far behind y). The back is left open against the cabinet."""
    v, f = [], []
    for i, d in profile: v += [(x0 + i, y + d, z0 + i), (x1 - i, y + d, z0 + i), (x1 - i, y + d, z1 - i), (x0 + i, y + d, z1 - i)]
    for k in range(len(profile) - 1): a, b = 4 * k, 4 * k + 4; f += [(a + i, a + (i + 1) % 4, b + (i + 1) % 4, b + i) for i in range(4)]
    f.append(tuple(range(len(v) - 4, len(v)))); o = mesh("front", v, f, mat); world_uv(o); shift(o, seed); return o


def shift(o, seed):
    for d in o.data.uv_layers[0].data: d.uv = (d.uv[0] + seed * 0.377, d.uv[1] + seed * 0.613)


def door(x0, x1, z0, z1, y, seed=0):
    """Frame, a sharp little step down, a bevel that rises to the middle, and a step up to the flat field."""
    s = 0.056; return front(x0, x1, z0, z1, y, [(0, T), (0, 0.0035), (0.0008, 0.0018), (0.0026, 0.0004), (0.0045, 0), (s, 0), (s + 0.0008, 0.0008), (s + 0.0012, 0.0062), (s + 0.003, 0.0066), (s + 0.0285, 0.0028), (s + 0.029, 0.0010), (s + 0.0302, 0.0004)], seed=seed)


def drawer(x0, x1, z0, z1, y, seed=0):
    """A slab with a lip, a wide bevel, and a raised field."""
    return front(x0, x1, z0, z1, y, [(0, T), (0, 0.0095), (0.0007, 0.0082), (0.002, 0.0075), (0.0095, 0.0070), (0.034, 0.0022), (0.0345, 0.0005), (0.0355, 0)], seed=seed)


def leaf(x0, x1, z0, z1, y, seed=0):
    """A door that opens: the same front as door(), with edges and a finished back that has a flat field set in a little."""
    s = 0.056; F = [(0, 0.0035), (0.0008, 0.0018), (0.0026, 0.0004), (0.0045, 0), (s, 0), (s + 0.0008, 0.0008), (s + 0.0012, 0.0062), (s + 0.003, 0.0066), (s + 0.0285, 0.0028), (s + 0.029, 0.0010), (s + 0.0302, 0.0004)]
    B = [(s + 0.0060, T - 0.0040), (s + 0.0045, T - 0.0036), (s + 0.0008, T - 0.0004), (s, T), (0.0010, T), (0, T - 0.0010)]; return closed_front(x0, x1, z0, z1, y, B + F, seed)


def slab_front(x0, x1, z0, z1, y, seed=0):
    """A drawer front that opens: the same as drawer(), closed at the back."""
    return closed_front(x0, x1, z0, z1, y, [(0.0010, T), (0, T - 0.0010), (0, 0.0095), (0.0007, 0.0082), (0.002, 0.0075), (0.0095, 0.0070), (0.034, 0.0022), (0.0345, 0.0005), (0.0355, 0)], seed)


def closed_front(x0, x1, z0, z1, y, profile, seed):
    v, f = [], []
    for i, d in profile: v += [(x0 + i, y + d, z0 + i), (x1 - i, y + d, z0 + i), (x1 - i, y + d, z1 - i), (x0 + i, y + d, z1 - i)]
    for k in range(len(profile) - 1): a, b = 4 * k, 4 * k + 4; f += [(a + i, a + (i + 1) % 4, b + (i + 1) % 4, b + i) for i in range(4)]
    f += [(0, 1, 2, 3), tuple(range(len(v) - 4, len(v)))]; o = mesh("front", v, f, PAINT); world_uv(o); shift(o, seed); return o


def hinged(name, parts, at):
    """A part that moves: joined, with its origin on the hinge line or where a drawer starts."""
    for p in parts:
        if not p.data.uv_layers: world_uv(p)
    o = join(name, parts); at = Vector(at); o.data.transform(Matrix.Translation(-at)); o.location = at; o["role"] = "dynamic"; return o


def carcass(x0, x1, z0, z1, y, back, holes, shelves=(), decks=(), walls=(), seed=0, ends=(T, T), lid=(T, T)):
    """A cabinet one can look into: a face frame around its openings, two sides, floor, top, and back, with loose shelves on pins.
    y: face of the frame, back: the wall behind it. holes: (x0, x1, z0, z1) from left to right, those above each other as one list of heights.
    decks: heights where a board separates what is above from what is below. walls: where an upright board stands. ends, lid: how thick the sides, and the floor and top are."""
    P = []; n = seed; b = lambda lo, hi, bevel=0: P.append(board(lo, hi, bevel=bevel, seed=n + len(P)))
    x = x0
    for a, c, zs in holes:                                      # the frame, cut into pieces that only touch
        b((x, y, z0), (a, y + T, z1)); low = z0
        for p, q in zs: b((a, y, low), (c, y + T, p)); low = q
        b((a, y, low), (c, y + T, z1)); x = c
    b((x, y, z0), (x1, y + T, z1)); f = y + T
    b((x0, f, z0), (x0 + ends[0], back, z1)); b((x1 - ends[1], f, z0), (x1, back, z1)); i0, i1 = x0 + ends[0], x1 - ends[1]
    b((i0, f, z0), (i1, back, z0 + lid[0])); b((i0, f, z1 - lid[1]), (i1, back, z1)); b((i0, back - 0.005, z0 + lid[0]), (i1, back, z1 - lid[1]))
    for x, p, q in walls: b((x - T / 2, f, p), (x + T / 2, back - 0.005, q))
    for a, c, z in decks: b((a, f, z - 0.012), (c, back - 0.005, z))
    for a, c, z, deep in shelves:
        P.append(board((a + 0.0015, back - 0.005 - deep, z - 0.016), (c - 0.0015, back - 0.0055, z), bevel=0.0012, seed=n + len(P)))
        for px in (a, c):
            for py in (back - deep + 0.022, back - 0.040): s = 1 if px == a else -1; P.append(box("pin", (min(px, px + s * 0.007), py - 0.0025, z - 0.0205), (max(px, px + s * 0.007), py + 0.0025, z - 0.0162), NICKEL, bevel=0.0006)); world_uv(P[-1])
    return P


def spin(profile, segments=10):
    """Points of a turned bar along X: (x, radius)."""
    v, f = [], []; n = segments
    for x, r in profile: v += [(x, r * math.cos(i * math.tau / n), r * math.sin(i * math.tau / n)) for i in range(n)]
    for k in range(len(profile) - 1): f += [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for i in range(n)]
    f += [tuple(range(n)), tuple(range(len(v) - n, len(v)))]; return v, f


def pull(x, z, y, upright=False):
    """A turned nickel bar with a collar over each post and a ball at each end, 125 mm long. y is the face it sits on."""
    e = [(0.0622, 0.0014), (0.0608, 0.0036), (0.0584, 0.0044), (0.0562, 0.0036), (0.0545, 0.0024), (0.0520, 0.0048), (0.0495, 0.0056), (0.0470, 0.0048), (0.0450, 0.0031)]
    v, f = spin([(-a, r) for a, r in e] + [(0, 0.0034)] + [(a, r) for a, r in e[::-1]]); off = 0.026; parts = [mesh("bar", v, f, NICKEL, angle=50, hard=False)]
    for s in (-1, 1):
        pv, pf = spin([(0, 0.0062), (0.0016, 0.0062), (0.0030, 0.0044), (0.0060, 0.0031), (0.0200, 0.0033), (0.0240, 0.0040)], 8); parts.append(mesh("post", [(s * 0.0495 + b, -a + off, c) for a, b, c in pv], pf, NICKEL, angle=50, hard=False))
    o = join("pull", parts); m = Matrix.Translation((x, y - off, z)) @ (Matrix.Rotation(math.radians(90), 4, "Y") if upright else Matrix()); o.data.transform(m); return o


def hinge(x, z, y, side):
    """The part of the hinge that shows: a leaf with pointed ends on the frame and a barrel with ball tips beside the door.
    x is the edge of the door, y the face of the frame. side -1: the frame is to the left."""
    w, h = 0.013, 0.027; out = [(0.0, -h), (w * 0.55, -h + 0.0008), (w, -h + 0.009), (w, h - 0.009), (w * 0.55, h - 0.0008), (0.0, h)]; b = 0.0004
    v = [(x + side * a, y - 0.0002, z + c) for a, c in out] + [(x + side * (a * 0.96 + b), y - 0.0016, z + c * 0.985) for a, c in out]; n = len(out)
    leaf = mesh("leaf", v, [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], NICKEL)
    p = [(-0.0335, 0.0010), (-0.0314, 0.0028), (-0.0292, 0.0014), (-0.0280, 0.0036), (-0.0095, 0.0036), (-0.0091, 0.0030)]
    bv, bf = spin(p + [(-a, r) for a, r in p[::-1]], 8); bar = mesh("barrel", [(x + side * 0.0036 + c, y - 0.0040 + b, z + a) for a, b, c in bv], bf, NICKEL, angle=50, hard=False)
    parts = [leaf, bar]
    for s in (-1, 1):
        c = [(0, 0), (0.0026, 0)]; q = [(x + side * 0.0088 + 0.0024 * math.cos(i * math.tau / 8), y - 0.0016 - k, z + s * 0.012 + 0.0024 * math.sin(i * math.tau / 8)) for k in (0, 0.0006) for i in range(8)]
        parts.append(mesh("screw", q, [tuple(range(8, 16))] + [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)], NICKEL))
    return join("hinge", parts)


def hinges(edge, z0, z1, y, side, inset=0.075): return [hinge(edge, z, y, side) for z in (z0 + inset, z1 - inset)]


def board(lo, hi, mat=PAINT, bevel=0.0012, seed=0):
    o = box("board", lo, hi, mat, bevel=bevel); world_uv(o); shift(o, seed) if seed else None; return o


def outline(x0, x1, y0, y1, r0, r1, n=6):
    """The edge of a counter seen from above, from the back left around the front to the back right. r0, r1 round the two front corners."""
    p = [(x0, y1)]
    for cx, r, a0 in ((x0, r0, 180), (x1, r1, 270)):
        if r <= 0: p.append((cx, y0)); continue
        c = (cx + r if a0 == 180 else cx - r, y0 + r); p += [(c[0] + r * math.cos(math.radians(a0 + 90 * i / n)), c[1] + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return p + [(x1, y1)]


def slab(name, x0, x1, y0, y1, z1, thick=0.04, ends=(False, False), radius=(0, 0), hole=None, offset=(0, 0)):
    """A granite counter with a full bullnose in front, and at the ends that are free. hole: outline of a sink cutout, rounded the same way."""
    r = thick / 2; steps = [(r * (1 - math.sin(a)), r * (1 - math.cos(a))) for a in (math.radians(t) for t in (0, 20, 40, 60, 80, 100, 120, 140, 160, 180))]     # inset, depth below the top
    bm = bmesh.new(); rings = []
    for d, h in steps:
        o = outline(x0 + (d if ends[0] else 0), x1 - (d if ends[1] else 0), y0 + d, y1, max(radius[0] - d, 0.002) if radius[0] else 0, max(radius[1] - d, 0.002) if radius[1] else 0); rings.append([bm.verts.new((x, y, z1 - h)) for x, y in o])
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        bm.faces.new((a[-1], a[0], b[0], b[-1]))
    loops = [rings[0]]; low = [rings[-1]]
    if hole:
        c = Vector((sum(p[0] for p in hole) / len(hole), sum(p[1] for p in hole) / len(hole))); hr = []; n = len(hole)
        nor = []
        for i in range(n):
            a, b = Vector(hole[i - 1]), Vector(hole[(i + 1) % n]); t = (b - a).normalized(); m = Vector((t.y, -t.x)); nor.append(m if m.dot(Vector(hole[i]) - c) > 0 else -m)
        for d, h in ((0.010, 0), (0.0066, 0.0006), (0.0036, 0.0022), (0.0012, 0.005), (0, 0.010), (0, thick)): hr.append([bm.verts.new((*(Vector(p) + m * d), z1 - h)) for p, m in zip(hole, nor)])
        for a, b in zip(hr, hr[1:]):
            for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        loops.append(hr[0]); low.append(hr[-1])
    for group in (loops, low):
        edges = []
        for l in group:
            for i in range(len(l)): edges.append(bm.edges.get((l[i], l[(i + 1) % len(l)])) or bm.edges.new((l[i], l[(i + 1) % len(l)])))
        bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, GRANITE); harden(o, 40)
    uv = me.uv_layers.new(name="UVMap"); s = 1.1                     # the pattern runs over the round edge without a seam
    for l in me.loops:
        v = me.vertices[l.vertex_index]; x, y, z = v.co; n = Vector((v.normal.x, v.normal.y)); n = n.normalized() * min(1, n.length * 3) if n.length > 0.02 else n; d = (z1 - z) * 1.25; uv.data[l.index].uv = ((x + n.x * d + offset[0]) / s, (y + n.y * d + offset[1]) / s)
    return o


def tiles(x0, x1, z0, z1, y, start, holes=()):
    """Tile on the wall, 8 mm thick, its face at y. start is the height where the lowest full course begins. holes: (x0, x1, z0, z1)."""
    xs = sorted({x0, x1, *(h[0] for h in holes), *(h[1] for h in holes)}); zs = sorted({z0, z1, *(h[2] for h in holes), *(h[3] for h in holes)}); cells = {(i, k) for i in range(len(xs) - 1) for k in range(len(zs) - 1) if not any(h[0] <= xs[i] < h[1] and h[2] <= zs[k] < h[3] for h in holes)}
    V, F = [], []
    def quad(*q): F.append(tuple(range(len(V), len(V) + 4))); V.extend(q)
    b = y + 0.008
    for i, k in cells:
        a, c, d, e = xs[i], xs[i + 1], zs[k], zs[k + 1]; quad((a, y, d), (c, y, d), (c, y, e), (a, y, e))
        if (i - 1, k) not in cells: quad((a, b, d), (a, y, d), (a, y, e), (a, b, e))
        if (i + 1, k) not in cells: quad((c, y, d), (c, b, d), (c, b, e), (c, y, e))
        if (i, k - 1) not in cells: quad((a, b, d), (c, b, d), (c, y, d), (a, y, d))
        if (i, k + 1) not in cells: quad((a, y, e), (c, y, e), (c, b, e), (a, b, e))
    me = bpy.data.meshes.new("tiles"); me.from_pydata(V, [], F); o = add("tiles", me, TILE); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bm.to_mesh(me); bm.free(); harden(o, 30)
    uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: x, yy, z = me.vertices[l.vertex_index].co; uv.data[l.index].uv = ((x + (yy - y)) / (8 * 0.1545), (z - start + (yy - y)) / (8 * 0.0782))
    return o


def crown(x0, x1, y, z0, z1, back, ends=(True, True)):
    """The small strip along the top of the wall cabinets: flat, with a round nose at the bottom. y is its face."""
    prof = [(0.012, z0), (0.004, z0 + 0.001), (0.0008, z0 + 0.004), (0, z0 + 0.009), (0, z1)]; v, f = [], []
    for d, z in prof: v += [(x0 + (d if ends[0] else 0), back, z), (x0 + (d if ends[0] else 0), y + d, z), (x1 - (d if ends[1] else 0), y + d, z), (x1 - (d if ends[1] else 0), back, z)]
    n = len(prof)
    for k in range(n - 1): a, b = 4 * k, 4 * k + 4; f += [(a + i, a + i + 1, b + i + 1, b + i) for i in range(3)]
    f += [(0, 1, 2, 3), (4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1)]; o = mesh("crown", v, f, PAINT); world_uv(o, along="x" if False else None); return o


def finish(name, parts, role="shell"):
    o = join(name, parts); o["role"] = role; return o
