"""Shared shapes for the kitchen appliances: lofts through rounded rectangles, bars with a flat section, wire racks, bottles, and printed quads."""
import math
from bl.common import *

STEEL, STEEL_V, BLACK, GLOSS, CHROME, GLASS = "steel-brushed", "steel-brushed-vertical", "plastic-black-satin", "screen-black-gloss", "metal-chrome-polished", "glass-clear"


def rr(a0, a1, b0, b1, r, k=4):
    """Points around a rounded rectangle, counterclockwise. r is one radius, or four: lower left, lower right, upper right, upper left."""
    rs = r if isinstance(r, (tuple, list)) else (r,) * 4; p = []
    for (cx, cy, s), q in zip(((a0, b0, 180), (a1, b0, 270), (a1, b1, 0), (a0, b1, 90)), rs):
        q = max(q, 1e-5); mx, my = cx + (q if cx == a0 else -q), cy + (q if cy == b0 else -q); p += [(mx + q * math.cos(math.radians(s + 90 * i / k)), my + q * math.sin(math.radians(s + 90 * i / k))) for i in range(k + 1)]
    return p


def skin(name, rings, mat, mats=None, caps=(True, True), role="shell", angle=35, warp=None, uv=True, closed=False, hard=True):
    """Joins rings of points with faces. mats: which of the materials each gap between rings gets, then the two caps."""
    bm = bmesh.new(); f = warp or (lambda p: p); V = [[bm.verts.new(f(p)) for p in r] for r in rings]; n = len(rings[0]); m = mats or [0] * (len(rings) + 2)
    pairs = list(zip(V, V[1:])) + ([(V[-1], V[0])] if closed else [])
    for g, (a, b) in enumerate(pairs):
        for i in range(n):
            q = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
            if (q[0].co - q[1].co).length < 1e-6 and (q[2].co - q[3].co).length < 1e-6: continue
            try: bm.faces.new(q).material_index = m[g]
            except ValueError: pass
    if not closed:
        for c, r, i in ((caps[0], V[0], -2), (caps[1], V[-1], -1)):
            if c: bm.faces.new(r).material_index = m[i]
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role)
    harden(o, angle) if hard else smooth(o, angle)
    if uv: world_uv(o)
    return o


def loft(name, rings, mat, plane="xz", k=4, **kw):
    """rings: (low a, high a, low b, high b, radius, position on the third axis). plane xz faces the room, xy stands on the floor, yz looks sideways."""
    put = {"xz": lambda a, b, c: Vector((a, c, b)), "xy": lambda a, b, c: Vector((a, b, c)), "yz": lambda a, b, c: Vector((c, a, b))}[plane]
    return skin(name, [[put(a, b, r[5]) for a, b in rr(*r[:5], k)] for r in rings], mat, **kw)


def solid(name, a0, a1, b0, b1, c0, c1, mat, r=0.006, e=0.0025, plane="xz", k=4, ends=(True, True), **kw):
    """A block with rounded corners and softly rounded edges at both ends."""
    q = [(a0 + d, a1 - d, b0 + d, b1 - d, max(r - d, 0.0004)) for d in (e, e * 0.35, 0)]; s = 1 if c1 > c0 else -1
    R = ([(*q[0], c0), (*q[1], c0 + s * e * 0.35), (*q[2], c0 + s * e)] if ends[0] else [(*q[2], c0)]) + ([(*q[2], c1 - s * e), (*q[1], c1 - s * e * 0.35), (*q[0], c1)] if ends[1] else [(*q[2], c1)])
    return loft(name, R, mat, plane, k, **kw)


def path(points, steps=6):
    """A smooth line through points."""
    P = [Vector(p) for p in points]; out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
        out += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / steps for i in range(steps))]
    return out + [P[-1]]


def sweep(name, line, section, mat, up=(0, 0, 1), closed=False, scale=None, **kw):
    """Pulls a section (points in side, up) along a line of points."""
    up = Vector(up); L = [Vector(p) for p in line]; n = len(L); R = []
    for i, p in enumerate(L):
        d = ((L[(i + 1) % n] - L[i - 1]) if closed else (L[min(i + 1, n - 1)] - L[max(i - 1, 0)])).normalized(); s = d.cross(up).normalized(); u = s.cross(d); k = scale(i / (n - 1)) if scale else 1
        R.append([p + s * a * k + u * b * k for a, b in section])
    return skin(name, R, mat, closed=closed, **kw)


def ring(r, n=8, ry=None): return [(r * math.cos(i * math.tau / n), (ry or r) * math.sin(i * math.tau / n)) for i in range(n)]


def wire(name, line, r, mat=CHROME, n=6, closed=False, up=(0, 0, 1), **kw): return sweep(name, line, ring(r, n), mat, up=up, closed=closed, angle=70, hard=False, uv=False, **kw)


def turn(name, profile, mat, at=(0, 0, 0), axis="z", segments=32, **kw):
    """Lathe, then point it: axis z up, -y toward the room, x sideways."""
    o = lathe(name, profile, mat, segments=segments, **kw); m = {"z": Matrix(), "-y": Matrix.Rotation(math.radians(90), 4, "X"), "y": Matrix.Rotation(math.radians(-90), 4, "X"), "x": Matrix.Rotation(math.radians(90), 4, "Y"), "-x": Matrix.Rotation(math.radians(-90), 4, "Y")}[axis]
    o.data.transform(Matrix.Translation(at) @ m); return o


def quad(name, corners, mat, uv=(0, 0, 1, 1), role="shell"):
    """One flat picture. corners: lower left, lower right, upper right, upper left as seen from the front."""
    me = bpy.data.meshes.new(name); me.from_pydata([Vector(c) for c in corners], [], [(0, 1, 2, 3)]); l = me.uv_layers.new(name="UVMap"); u0, v0, u1, v1 = uv
    for d, t in zip(l.data, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): d.uv = t
    return add(name, me, mat, role=role)


def pivot(o, at, role="dynamic"):
    """Puts the object's own origin at a hinge or handle."""
    at = Vector(at); o.data.transform(Matrix.Translation(-at)); o.location = at; o["role"] = role; return o


def together(name, parts, role="shell"):
    for p in parts:
        if not p.data.uv_layers: world_uv(p)
    o = join(name, list(parts)); o["role"] = role; return o


def rounded(pts, r, k=4, closed=False):
    """Rounds the corners of a line of points, for bent wire."""
    P = [Vector(p) for p in pts]; n = len(P); out = []
    for i, p in enumerate(P):
        if not closed and i in (0, n - 1): out.append(p); continue
        a, b = P[i - 1] - p, P[(i + 1) % n] - p; q = min(r, a.length * 0.49, b.length * 0.49); s, e = p + a.normalized() * q, p + b.normalized() * q
        out += [s * (1 - t) ** 2 + p * 2 * t * (1 - t) + e * t * t for t in (j / k for j in range(k + 1))]
    return out


def miter(name, x0, x1, z0, z1, width, y0, y1, e=0.0014):
    """A steel frame from four bars cut at 45 degrees, brushed along each bar, with fine seams at the corners. y0 is the front."""
    out = []; g = 0.00012
    for side in range(4):
        prof = [(0, y1), (0, y0 + e), (e * 0.3, y0 + e * 0.3), (e, y0), (width - e, y0), (width - e * 0.3, y0 + e * 0.3), (width, y0 + e), (width, y1)]     # (inset, y)
        pts = {0: lambda i, t: ((x0 + i + g) if t == 0 else (x1 - i - g), z0 + i), 1: lambda i, t: ((x0 + i + g) if t == 0 else (x1 - i - g), z1 - i), 2: lambda i, t: (x0 + i, (z0 + i + g) if t == 0 else (z1 - i - g)), 3: lambda i, t: (x1 - i, (z0 + i + g) if t == 0 else (z1 - i - g))}[side]
        out.append(skin("bar", [[Vector((pts(i, t)[0], y, pts(i, t)[1])) for i, y in prof] for t in (0, 1)], STEEL if side < 2 else STEEL_V))
    return out


def rack(x0, x1, y0, y1, z, mat, bars=14, r=0.0016, frame=0.0026, cross=2, along="y"):
    """A wire shelf: a bent frame, thin bars from front to back, and cross bars under them. z is the top."""
    P = [wire("frame", rounded([(x0, y0, z - frame), (x1, y0, z - frame), (x1, y1, z - frame), (x0, y1, z - frame)], 0.012, 3, closed=True), frame, mat, closed=True)]
    if along == "y":
        for i in range(bars): x = x0 + (x1 - x0) * (i + 1) / (bars + 1); P.append(wire("bar", [(x, y0, z - r), (x, y1, z - r)], r, mat))
        for i in range(cross): y = y0 + (y1 - y0) * (i + 1) / (cross + 1); P.append(wire("cross", [(x0, y, z - 2 * r - frame), (x1, y, z - 2 * r - frame)], frame * 0.9, mat, up=(0, 0, 1)))
    return P


def mark(name, corners, mat):
    """A small flat mark without a picture."""
    o = quad(name, corners, mat); world_uv(o); return o


def pane(x0, x1, z0, z1, y, mat=GLASS):
    """One sheet of glass that faces the room. The glass material already counts both of its surfaces."""
    o = quad("pane", [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], mat, role="glass"); world_uv(o); return o


def display(corners, name="display"): return quad(name, corners, "display-black-glass", role="dynamic")


def marks(panel, x, y, z, w, h, mat="panel-print-kitchen", lean=0.0):
    """The part of the printed sheet that belongs to a control panel, as a flat picture facing the room. x, z is its middle."""
    ATLAS = 0.32; P = {"range": (0.004, 0.224, 0.262, 0.092), "microwave": (0.004, 0.004, 0.092, 0.216), "toaster-oven": (0.100, 0.176, 0.216, 0.044), "coffee": (0.100, 0.112, 0.060, 0.060), "air-fryer": (0.164, 0.112, 0.120, 0.060)}
    a, b, pw, ph = P[panel]; c = Vector((x, y, z)); X = Vector((1, 0, 0)); U = Vector((0, math.sin(lean), math.cos(lean)))
    return quad(panel, [c - X * w / 2 - U * h / 2, c + X * w / 2 - U * h / 2, c + X * w / 2 + U * h / 2, c - X * w / 2 + U * h / 2], mat, (a / ATLAS, b / ATLAS, (a + pw) / ATLAS, (b + ph) / ATLAS))
