"""Frames, mats, glass, canvases, and sheets for everything that hangs on a wall. Shared by all assets/art-*/build.py.

The wall is at y=0 and the piece faces -Y. x=0, z=0 is the middle of the piece. Sizes in meters, width first.
"""
import math, zlib
import bmesh
from bl.common import *

def _path(profile):
    """Turns [(x across the frame, y out of the wall, radius)] into points with rounded corners."""
    P = [Vector((x, y)) for x, y, *_ in profile]; R = [c[2] if len(c) > 2 else 0 for c in profile]; out = []
    for i, p in enumerate(P):
        if i in (0, len(P) - 1) or R[i] == 0: out.append(p); continue
        a, b = (P[i - 1] - p), (P[i + 1] - p); r = min(R[i], a.length * 0.49, b.length * 0.49); a.normalize(); b.normalize(); n = 3
        out += [((1 - t) ** 2 * (p + a * r) + 2 * t * (1 - t) * p + t * t * (p + b * r)) for t in (k / n for k in range(n + 1))]
    return out


def ring(name, outer, profile, mat, role="shell", inner=None, seed=None, angle=30):
    """Sweeps a profile around a rectangle, with mitred corners. outer: (x0, z0, x1, z1). profile: [(across, out, radius)] from the outside in.
    With `inner` the four sides may have different widths: across then runs from 0 (outer edge) to 1 (inner edge)."""
    pts = _path(profile); x0, z0, x1, z1 = outer; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); spec = material_spec(mat); su, sv = spec.get("size_m", [1, 1]); upright = spec.get("grain_v", mat in ("wood-walnut", "wood-whitewash")); seed = zlib.crc32((seed or name).encode())
    if inner: I = inner; at = lambda s: (x0 + (I[0] - x0) * s, z0 + (I[1] - z0) * s, x1 + (I[2] - x1) * s, z1 + (I[3] - z1) * s)
    else: at = lambda s: (x0 + s, z0 + s, x1 - s, z1 - s)
    loops = []; run = [0.0]
    for p in pts: a = at(p.x); loops.append([bm.verts.new((x, -p.y, z)) for x, z in ((a[0], a[1]), (a[2], a[1]), (a[2], a[3]), (a[0], a[3]))])
    for p, q in zip(pts, pts[1:]): d = q - p; run.append(run[-1] + math.hypot(d.x * ((inner[0] - x0) if inner else 1), d.y))
    for A, B, ra, rb in zip(loops, loops[1:], run, run[1:]):
        for i in range(4):
            j = (i + 1) % 4; f = bm.faces.new((A[i], A[j], B[j], B[i])); off = ((seed >> (i * 5)) % 97) / 97
            for l, r in zip(f.loops, (ra, ra, rb, rb)):
                c = l.vert.co; u = c.x if i in (0, 2) else c.z; w = (r / sv + off * 3.7, u / su + off * 5.3); l[uv].uv = w if upright else (u / su + off * 5.3, r / sv + off * 3.7)
    me = bpy.data.meshes.new(name); bm.normal_update()
    if sum(f.normal.y * f.calc_area() for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, angle); return o


def picture(name, w, h, y, mat, role="shell", box_=None):
    """The print itself, a flat face. Its texture runs from 0 to 1. box_: other place (x0, z0, x1, z1) and the part of the picture to show there."""
    (x0, z0, x1, z1), (u0, v0, u1, v1) = box_ or ((-w / 2, -h / 2, w / 2, h / 2), (0, 0, 1, 1)); me = bpy.data.meshes.new(name); me.from_pydata([(x0, -y, z0), (x1, -y, z0), (x1, -y, z1), (x0, -y, z1)], [], [(0, 1, 2, 3)]); l = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((u0, v0), (u1, v0), (u1, v1), (u0, v1))): l.data[i].uv = c
    return add(name, me, mat, role=role)


def slab(name, w, h, y0, y1, mat, role="shell", bevel=0.0, center=(0, 0)):
    x, z = center; o = box(name, (x - w / 2, -y1, z - h / 2), (x + w / 2, -y0, z + h / 2), mat, bevel=bevel, role=role); world_uv(o); return o


def big(w, h): return "shell" if max(w, h) > 0.25 else "dynamic"


def finish(parts, name, role):
    o = join(name, parts); o["role"] = role; return o


def framed(art, size, width, mat="paint-black-wood", depth=0.018, lip=0.005, profile=None, board=None, opening=None, glass=False, radius=0.0012, core="paint-efeee9"):
    """A framed picture. width: visible width of the frame. board: material of the mat, whose cut opening is `opening`."""
    W, H = size; role = big(W, H); w, h = W - 2 * width, H - 2 * width; back = depth - lip; r = radius
    profile = profile or [(0, 0), (0, depth, r), (width, depth, r), (width, back)]; parts = [ring("frame", (-W / 2, -H / 2, W / 2, H / 2), profile, mat, seed=art)]; y = back
    if board:
        ow, oh = opening; t = 0.0014; parts.append(ring("mat", (-w / 2 - 0.002, -h / 2 - 0.002, w / 2 + 0.002, h / 2 + 0.002), [(0, back), (1, back)], board, inner=(-ow / 2 - t, -oh / 2 - t, ow / 2 + t, oh / 2 + t), seed=art + "mat"))
        parts.append(ring("cut", (-ow / 2 - t, -oh / 2 - t, ow / 2 + t, oh / 2 + t), [(0, back), (t, back - t)], core)); parts.append(picture("picture", ow, oh, back - t, f"art-{art}"))
    else: parts.append(picture("picture", w, h, back - 0.0002, f"art-{art}"))
    parts.append(slab("backing", W - 2 * width * 0.45, H - 2 * width * 0.45, 0.0012, 0.0035, "cardboard-gray")); finish(parts, "art", role)
    if glass: slab("glass", w + 0.0008, h + 0.0008, back + 0.0006, back + 0.0022, "glass-clear", role="glass")


def canvas(art, size, depth=0.02, r=0.0025, role=None):
    """A canvas on a stretcher. Around the edge the picture is mirrored, as printers do."""
    W, H = size; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rings = [(0.0, 0.0012, depth), (0.004, 0.0, depth - 0.004), (depth - r, 0.0, r), (depth - r * 0.62, r * 0.10, r * 0.6), (depth - r * 0.28, r * 0.30, r * 0.3), (depth - r * 0.06, r * 0.64, 0.0), (depth, r, -r)]
    at = [[bm.verts.new((sx * (W / 2 - i), -y, sz * (H / 2 - i))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for y, i, _ in rings]
    def put(l, d=None, side=None):
        u, v_ = l.vert.co.x / W + 0.5, l.vert.co.z / H + 0.5; e = abs(d) if d is not None else 0
        if side == 0: v_ = e / H
        if side == 2: v_ = 1 - e / H
        if side == 1: u = 1 - e / W
        if side == 3: u = e / W
        l[uv].uv = (min(max(u, 0.001), 0.999), min(max(v_, 0.001), 0.999))
    for (A, (_, _, da)), (B, (_, _, db)) in zip(zip(at, rings), list(zip(at, rings))[1:]):
        for i in range(4):
            j = (i + 1) % 4; f = bm.faces.new((A[i], A[j], B[j], B[i]))
            for l, d in zip(f.loops, (da, da, db, db)): put(l, d, i)
    f = bm.faces.new(at[-1]); bm.normal_update()
    for l in f.loops: put(l)
    if f.normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("art"); bm.to_mesh(me); bm.free(); o = add("art", me, f"art-{art}", role=role or big(W, H)); harden(o, 40)
    return o


def clipped(art, size, board=0.0030):
    """A print between a back board and a sheet of glass, held by a small spring clip in the middle of every side."""
    W, H = size; parts = [slab("backing", W, H, 0.0008, 0.0008 + board, "cardboard-gray", bevel=0.0003), picture("picture", W - 0.0006, H - 0.0006, 0.0011 + board, f"art-{art}")]; t = 0.0006; f = board + 0.0037
    legs = [(0, 0.016), (0, -0.0012), (f + t, -0.0012), (f + t, 0.0032), (f, 0.0032), (f, -0.0005), (t, -0.0005), (t, 0.016)]     # out of the wall, in from the edge
    for k, (sx, sz) in enumerate(((0, 1), (0, -1), (1, 0), (-1, 0))):
        bm = bmesh.new(); spot = lambda s, y, i: (s, -y, sz * (H / 2 - i)) if sz else (sx * (W / 2 - i), -y, s); A, B = ([bm.verts.new(spot(s, *p)) for p in legs] for s in (-0.007, 0.007)); n = len(legs)
        for m in range(n): bm.faces.new((A[m], A[(m + 1) % n], B[(m + 1) % n], B[m]))
        for V in (A, B):
            for q in ((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)): bm.faces.new([V[c] for c in q])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(f"clip{k}"); bm.to_mesh(me); bm.free(); o = add(f"clip{k}", me, "metal-nickel"); harden(o, 30); world_uv(o); parts.append(o)
    finish(parts, "art", big(W, H)); slab("glass", W, H, board + 0.0015, board + 0.0036, "glass-clear", role="glass", bevel=0.0004)


def sheet(art, size, lift=0.004, thick=0.0006, back="paint-e6e5e0"):
    """A loose print. The corners stand off the wall a little, the way paper does."""
    W, H = size; n = 10; role = big(W, H); seed = zlib.crc32(art.encode()); c = [0.35 + 0.65 * ((seed >> (6 * k)) % 64) / 63 for k in range(4)]; c = [q / max(c) for q in c]
    def out(u, v_):                                            # u, v from 0 to 1. Flat in the middle, corners curl
        k = c[(u > 0.5) + 2 * (v_ > 0.5)]; x, y = abs(2 * u - 1), abs(2 * v_ - 1); return 0.0008 + (lift - 0.0008) * k * max(0.0, (x + y - 0.9) / 1.1) ** 2
    parts = []
    for side, mat in ((1, f"art-{art}"), (0, back)):
        V = [((i / n - 0.5) * W, -out(i / n, j / n) - (thick if side else 0), (j / n - 0.5) * H) for j in range(n + 1) for i in range(n + 1)]; F = []
        for j in range(n):
            for i in range(n): a = j * (n + 1) + i; q = (a, a + 1, a + n + 2, a + n + 1); F.append(q if side else q[::-1])
        me = bpy.data.meshes.new(f"sheet{side}"); me.from_pydata(V, [], F); l = me.uv_layers.new(name="UVMap")
        for li, lp in enumerate(me.loops): x, _, z = V[lp.vertex_index]; l.data[li].uv = (x / W + 0.5, z / H + 0.5)
        o = add(f"sheet{side}", me, mat); smooth(o, 60); parts.append(o)
    rim = [i for i in range(n + 1)] + [j * (n + 1) + n for j in range(1, n + 1)] + [n * (n + 1) + i for i in range(n - 1, -1, -1)] + [j * (n + 1) for j in range(n - 1, 0, -1)]; A, B = (p.data.vertices for p in parts); m = len(rim); V = [tuple(A[i].co) for i in rim] + [tuple(B[i].co) for i in rim]
    me = bpy.data.meshes.new("rim"); me.from_pydata(V, [], [(k, m + k, m + (k + 1) % m, (k + 1) % m) for k in range(m)]); o = add("rim", me, back); world_uv(o); parts.append(o); return finish(parts, "art", role)


# ---------------------------------------------------------------- single pieces

def pewter(art, size, opening, depth=0.045):
    """Wide frame: a narrow speckled edge, a deep brushed hollow, and a flat speckled lip around the picture."""
    W, H = size; w, h = opening; O, I = (-W / 2, -H / 2, W / 2, H / 2), (-w / 2, -h / 2, w / 2, h / 2); m = (W - w) / 2; cut_ = lambda s: tuple(o + (i - o) * s for o, i in zip(O, I)); a, b = 0.0135 / m, 1 - 0.027 / m; speck, brush = "metal-pewter-speckled", "metal-pewter-brushed"
    parts = [ring("edge", O, [(0, 0), (0, depth, 0.003), (1, depth, 0.003), (1, depth - 0.004)], speck, inner=cut_(a), seed="edge"),
             ring("hollow", cut_(a), [(0, depth - 0.004), (0.10, depth - 0.0090, 0.0), (0.30, depth - 0.0175, 0.0), (0.55, depth - 0.0255, 0.0), (0.80, depth - 0.0310, 0.0), (1, depth - 0.0340)], brush, inner=cut_(b), seed="hollow", angle=40),
             ring("lip", cut_(b), [(0, depth - 0.0340), (0, depth - 0.0285, 0.0015), (1, depth - 0.0285, 0.0018), (1, depth - 0.0350)], speck, inner=I, seed="lip"),
             picture("picture", w, h, depth - 0.0347, f"art-{art}"), slab("backing", W - 0.03, H - 0.03, 0.0012, 0.0035, "cardboard-gray")]
    return finish(parts, "art", big(W, H))


def floated(art, size, inner, depth=0.036):
    """A canvas that stands free inside a thin frame, with a dark gap around it."""
    W, H = size; e = 0.0055; parts = [ring("frame", (-W / 2, -H / 2, W / 2, H / 2), [(0, 0), (0, depth, 0.0008), (e, depth, 0.0008), (e, 0.006)], "paint-black-wood", seed=art), picture("floor", W - 2 * e, H - 2 * e, 0.0060, "paint-black-wood")]
    c = canvas(art, inner, depth=depth - 0.010, r=0.002); c.location.y = -0.0062; apply_transform(c); return finish(parts + [c], "art", big(W, H))


BLOCKS = ((1, .8, 18.5, 12.6), (17.4, 0, 28.6, 12.4), (28, 1.2, 43.6, 13), (0, 12.2, 13, 29.6), (12.6, 12, 34, 29.8), (33.4, 12.6, 46, 29.4), (2.4, 29, 18, 40.6), (17.4, 29.2, 30, 42), (29.4, 28.8, 45, 41))
WINDOWS = ((2.6, 2.4, 17, 11.2), (19, 1.8, 27, 10.6), (29.6, 3, 42, 11.4), (2.4, 13.8, 10.6, 27.8), (14.2, 13.6, 32.6, 28), (35.2, 14.2, 43.4, 27.4), (4, 30.6, 16.8, 38.9), (19.4, 31.2, 28, 40), (31, 30.4, 43.4, 39))


def collage(art):
    """Nine blocks that overlap a little, each with its own window. Same numbers as in pictures.py: centimeters from the upper left corner."""
    W, H = 0.46, 0.42; spot = lambda r: (r[0] / 100 - W / 2, H / 2 - r[3] / 100, r[2] / 100 - W / 2, H / 2 - r[1] / 100); parts = []; high = (0.0185, 0.0220, 0.0170, 0.0205, 0.0195, 0.0180, 0.0215, 0.0175, 0.0200)
    for k, (b, w, d) in enumerate(zip(BLOCKS, WINDOWS, high)):
        i = spot(w); parts += [ring(f"block{k}", spot(b), [(0, 0), (0, d, 0.0010), (1, d, 0.0010), (1, 0.0120)], "paint-black-wood", inner=i, seed=f"block{k}"), picture(f"picture{k}", W, H, 0.0119, f"art-{art}", box_=(i, (i[0] / W + 0.5, i[1] / H + 0.5, i[2] / W + 0.5, i[3] / H + 0.5)))]
        slab(f"glass{k}", i[2] - i[0] + 0.0006, i[3] - i[1] + 0.0006, 0.0126, 0.0140, "glass-clear", role="glass", center=((i[0] + i[2]) / 2, (i[1] + i[3]) / 2))
    finish(parts, "art", "shell"); g = [o for o in bpy.data.objects if o.name.startswith("glass")]; finish(g, "glass", "glass")


def plate(name, outlines, y0, y1, mat, bevel=0.0012, role="shell"):
    """A flat shape with holes, cut from a board. outlines: the outer line and the holes, lists of (x, z)."""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = (y1 - y0) / 2 - bevel; c.bevel_depth = bevel; c.bevel_resolution = 1 if bevel > 0.001 else 0; c.offset = -bevel
    for line in outlines:
        s = c.splines.new("POLY"); s.points.add(len(line) - 1); s.use_cyclic_u = True
        for p, (x, z) in zip(s.points, line): p.co = (x, z, 0, 1)
    t = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(t); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); me.materials.clear()
    for v in me.vertices: x, z, d = v.co; v.co = (x, -(y0 + y1) / 2 - d, z)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.material_index = 0
    o = add(name, me, mat, role=role); harden(o, 35); world_uv(o); return o


def soften(points, radius, n=4):
    """Rounds the corners of a closed line. radius: one number, or one for each corner."""
    out = []; m = len(points)
    for i, p in enumerate(points):
        r = radius[i] if isinstance(radius, (list, tuple)) else radius; p = Vector(p)
        if r <= 0: out.append(tuple(p)); continue
        a, b = Vector(points[i - 1]) - p, Vector(points[(i + 1) % m]) - p; r = min(r, a.length * 0.49, b.length * 0.49); a.normalize(); b.normalize(); out += [tuple((1 - t) ** 2 * (p + a * r) + 2 * t * (1 - t) * p + t * t * (p + b * r)) for t in (k / n for k in range(n + 1))]
    return out


def boards():
    """Three small cutting boards that hang side by side, the middle one higher and behind the others."""
    parts = []; Z = -0.245
    #        middle x, width, underside, shoulder, top, y back, y front, board, letter
    for k, (x, w, z0, z1, z2, y0, y1, mat) in enumerate(((-0.155, 0.190, 0.000, 0.297, 0.432, 0.0140, 0.0290, "wood-board-brown"), (0.012, 0.174, 0.072, 0.362, 0.490, 0.0010, 0.0138, "paint-board-slate"), (0.1675, 0.165, 0.010, 0.288, 0.404, 0.0140, 0.0290, "paint-board-white"))):
        s = w / 0.190; neck, grip = 0.0150 * s ** 0.5, 0.0205 * s ** 0.5; h = w / 2; rise = 0.030 * s; zn = z1 + rise                       # shoulders sweep up into the neck
        right = [(neck + (h - 0.010 - neck) * t, zn - rise * (1 - math.cos(min(1.0, t / 0.66) * math.pi)) / 2 - 0.004 * t) for t in (q / 9 for q in range(10))]
        corner = [(h - 0.010 + 0.010 * math.sin(q * math.pi / 8), z1 - 0.014 + 0.010 * math.cos(q * math.pi / 8)) for q in range(1, 5)]; low = [(h - 0.012 + 0.012 * math.cos(q * math.pi / 8), z0 + 0.012 - 0.012 * math.sin(q * math.pi / 8)) for q in range(5)]
        zc = z2 - 0.030; top = [(grip * math.sin(q * math.pi / 12) if q else 0.0, zc + 0.030 * math.cos(q * math.pi / 12)) for q in range(7)] + [(grip - (grip - neck) * (1 - math.cos(t * math.pi)) / 2, zc - t * (zc - zn - 0.006)) for t in (0.33, 0.66, 1.0)]
        half = top + right + corner + low; line = [(x + a, b + Z) for a, b in half] + [(x - a, b + Z) for a, b in reversed(half) if a > 1e-6]; hole = [(x + 0.0082 * math.cos(q * math.pi / 8), zc + 0.004 + Z + 0.0165 * math.sin(q * math.pi / 8)) for q in range(16)]
        b = plate(f"board{k}", [line, hole], y0, y1, mat, bevel=0.0018); uv = b.data.uv_layers["UVMap"].data
        for l in uv: l.uv = (l.uv[0] + 0.37 * k, l.uv[1] + 0.61 * k)
        parts.append(b); zb = zn + 0.012 + Z; bw = neck + 0.0016; band = box(f"band{k}", (x - bw, -y1 - 0.0014, zb - 0.0115), (x + bw, -y0 + (0.0008 if k == 1 else 0.0014), zb + 0.0115), "leather-band-tan", bevel=0.0012); world_uv(band); parts.append(band)
        if k != 1: parts.append(slab(f"spacer{k}", w * 0.42, 0.16, 0.0, y0 + 0.0002, "paint-black-wood", center=(x + (-0.03 if k == 0 else 0.028), z0 + 0.15 + Z)))
        t0, t1 = y1 - 0.0003, y1 + 0.0032
        if k == 0:                                            # Y
            c, l, hgt = x + 0.004, z0 + 0.066 + Z, 0.172; a = 0.0165; W2 = 0.047; P = [(-a, 0), (a, 0), (a, 0.40), (W2, 1), (W2 - 0.032, 1), (0, 0.62), (-W2 + 0.032, 1), (-W2, 1), (-a, 0.40)]; parts.append(plate("letter-y", [[(c + p, l + q * hgt) for p, q in P]], t0, t1, "paint-e8e7e3", bevel=0.0006))
        if k == 2:                                            # M
            c, l, hgt = x + 0.001, z0 + 0.052 + Z, 0.160; W2 = 0.052; a = 0.024; P = [(-W2, 0), (-W2 + a, 0), (-W2 + a + 0.001, 0.62), (-0.0105, 0), (0.0105, 0), (W2 - a - 0.001, 0.62), (W2 - a, 0), (W2, 0), (W2, 1), (0.0185, 1), (0, 0.42), (-0.0185, 1), (-W2, 1)]; parts.append(plate("letter-m", [[(c + p, l + q * hgt) for p, q in P]], t0, t1, "wood-board-brown", bevel=0.0006))
        if k == 1:                                            # U with slabs, a thick and a thin leg
            c, l, hgt = x + 0.008, z0 + 0.062 + Z, 0.150; r = 0.047; arc = lambda cx, rx, rz, z, a0, a1, n: [(cx + rx * math.cos(a0 + (a1 - a0) * q / n), z + rz * math.sin(a0 + (a1 - a0) * q / n)) for q in range(n + 1)]
            out = arc(0.001, 0.0400, 0.046, 0.046, math.pi, 2 * math.pi, 14); inn = arc(0.0062, 0.0268, 0.034, 0.046, 0, -math.pi, 14)
            P = [(-0.052, hgt), (-0.052, hgt - 0.006), (-0.0390, hgt - 0.010)] + out + [(0.041, hgt - 0.010), (0.050, hgt - 0.006), (0.050, hgt), (0.024, hgt), (0.024, hgt - 0.006), (0.033, hgt - 0.010)] + inn + [(-0.0206, hgt - 0.010), (-0.009, hgt - 0.006), (-0.009, hgt)]
            parts.append(plate("letter-u", [[(c + p, l + q) for p, q in P]], t0, t1, "plastic-black-matte", bevel=0.0005))
    return finish(parts, "art", "shell")
