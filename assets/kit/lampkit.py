"""Parts that several lamps share: thin cloth and glass, bulbs, sockets, harps, and four-sided shades."""
import math
import numpy as np
from bl.common import *


def shell(name, P, mat, thick=0.0012, uv=None, wrap=False, role="shell", angle=50):
    """A thin sheet with two sides and closed edges. P[row][column] are points, rows from bottom to top; thick goes to the inside.
    uv[row][column] in meters; without it, distances along the sheet are used. wrap: the last column joins the first."""
    P = np.array(P, float); m, n = P.shape[:2]; su, sv = material_spec(mat).get("size_m", [1, 1])
    nxt = np.roll(P, -1, 1) if wrap else np.concatenate([P[:, 1:], P[:, -1:]], 1); prv = np.roll(P, 1, 1) if wrap else np.concatenate([P[:, :1], P[:, :-1]], 1)
    N = np.cross(nxt - prv, np.gradient(P, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); Q = P - N * thick
    if uv is None:
        cols = n + (1 if wrap else 0); ring = np.concatenate([P, P[:, :1]], 1) if wrap else P
        U = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(ring, axis=1), axis=2), 1)], 1); U -= U[:, -1:] / 2; V = np.concatenate([np.zeros((1, cols)), np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=2), 0)], 0); uv = np.dstack([U, V])
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); a = [[bm.verts.new(p) for p in r] for r in P]; b = [[bm.verts.new(p) for p in r] for r in Q]
    def face(vs, uvs):
        f = bm.faces.new(vs)
        for l, t in zip(f.loops, uvs): l[lay].uv = (t[0] / su, t[1] / sv)
    for i in range(m - 1):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n; t = [uv[i][j], uv[i][j + 1], uv[i + 1][j + 1], uv[i + 1][j]]; face([a[i][j], a[i][k], a[i + 1][k], a[i + 1][j]], t); face([b[i][j], b[i + 1][j], b[i + 1][k], b[i][k]], [t[0], t[3], t[2], t[1]])
    for i, flip in ((0, True), (m - 1, False)):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n; e = [a[i][j], a[i][k], b[i][k], b[i][j]]; o = np.array([0, thick]); t = [uv[i][j], uv[i][j + 1], uv[i][j + 1] + o, uv[i][j] + o]; face(e[::-1] if flip else e, t[::-1] if flip else t)
    if not wrap:
        for j, flip in ((0, False), (n - 1, True)):
            for i in range(m - 1): e = [a[i][j], a[i + 1][j], b[i + 1][j], b[i][j]]; o = np.array([thick, 0]); t = [uv[i][j], uv[i + 1][j], uv[i + 1][j] + o, uv[i][j] + o]; face(e[::-1] if flip else e, t[::-1] if flip else t)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, angle); return o


def turned(name, profile, mat, segments=48, turn=False, **kw):
    """lathe() whose texture runs around the piece instead of smearing. turn: the grain goes around instead of up."""
    o = lathe(name, profile, mat, segments=segments, **kw); me = o.data; su, sv = material_spec(mat).get("size_m", [1, 1]); uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    R = max(r for r, _ in profile); d = {}; s = 0
    for i, (r, z) in enumerate(profile): s += math.dist(profile[i - 1], (r, z)) if i else 0; d[(round(r, 6), round(z, 6))] = s
    keys = list(d); arr = np.array(keys)
    for p in me.polygons:
        c = [me.vertices[me.loops[i].vertex_index].co for i in p.loop_indices]; mid = p.center; a0 = math.atan2(mid.y, mid.x)
        for i, v in zip(p.loop_indices, c):
            r = math.hypot(v.x, v.y); a = math.atan2(v.y, v.x) if r > 1e-6 else a0; a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi
            s = a * R * 0.8, d[keys[np.abs(arr - (r, v.z)).sum(1).argmin()]]; uv.data[i].uv = (s[1] / su, s[0] / sv) if turn else (s[0] / su, s[1] / sv)
    return o


def place(o, at=(0, 0, 0), toward=None):
    """Turns a part whose axis is +Z toward a direction and moves it."""
    if toward is not None: o.rotation_euler = Vector(toward).normalized().to_track_quat("Z", "Y").to_euler()
    o.location = at; return apply_transform(o)


def bulb(name, at, toward=(0, 0, 1), size=1.0, segments=20):
    """Household bulb. `at` is where the glass meets the metal. size 1 is the usual 60 mm, 0.8 the small one."""
    p = [(12.6, -2), (13.0, 2), (15.4, 11), (20.0, 23), (25.6, 36), (29.0, 47), (30.0, 56), (28.8, 65), (24.6, 74), (17.0, 81.5), (8.4, 85.6), (0, 86.6)]
    g = lathe(name, [(r * size / 1000, z * size / 1000) for r, z in p], "bulb-warm", segments=segments, role="light"); place(g, at, toward)
    s = lathe(name + "-base", [(0.0118 * size, -0.012 * size), (0.0132 * size, -0.010 * size), (0.0132 * size, 0.0005), (0.0128 * size, 0.0012)], "metal-aluminum-satin", segments=segments, role="dynamic"); return g, place(s, at, toward)


def socket(at, toward=(0, 0, 1), mat="metal-brass-polished", key=True):
    """Metal lamp socket, 44 mm long. `at` is its rim, where the bulb screws in."""
    s = lathe("socket", [(0, -0.044), (0.0095, -0.044), (0.0125, -0.040), (0.0165, -0.034), (0.0172, -0.030), (0.0172, -0.004), (0.0180, -0.003), (0.0180, 0), (0.0160, 0.0005), (0.0145, -0.002), (0.0145, -0.010), (0, -0.010)], mat, segments=24, role="dynamic"); smooth(s, 40); out = [place(s, at, toward)]
    if key:
        k = lathe("socket-key", [(0.0016, 0), (0.0016, 0.012), (0.0052, 0.0125), (0.0060, 0.0150), (0.0052, 0.0178), (0, 0.0185)], "metal-black-powder", segments=10, role="dynamic"); out.append(place(k, Vector(at) + Vector((0.016, 0, -0.020)), (1, 0, 0)))
    return out


def harp(bottom, top, width=0.052, mat="metal-brass-polished"):
    """The wire loop from below the socket, around the bulb, up to the shade."""
    h = top - bottom; w = width; pts = [(0.013, 0), (0.020, 0.004), (w * 0.72, 0.13 * h), (w, 0.36 * h), (w * 0.98, 0.58 * h), (w * 0.70, 0.84 * h), (w * 0.30, 0.975 * h), (0, h)]
    line = curve(pts, 12); return rod("harp", [(x, 0, bottom + z) for x, z in line] + [(-x, 0, bottom + z) for x, z in line[-2::-1]], 0.0017, mat, segments=6)


def spider(z, reach, mat="metal-brass-polished", corners=True, dip=0.012):
    """Four wires and a ring that carry the shade from the harp. reach: (x, y) of the shade's frame at that height."""
    out = [lathe("spider-ring", [(0.0042, -0.0012), (0.0095, -0.0012), (0.0095, 0.0012), (0.0042, 0.0012), (0.0042, -0.0012)], mat, segments=16, role="dynamic")]; place(out[0], (0, 0, z))
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)) if corners else ((1, 0), (0, 1), (-1, 0), (0, -1)):
        d = Vector((sx * reach[0], sy * reach[1], 0)); out.append(rod("spider-arm", [d * 0.08 / max(d.length / 0.1, 1) + Vector((0, 0, z)), d * 0.55 + Vector((0, 0, z)), d * 0.9 + Vector((0, 0, z + dip * 0.7)), d + Vector((0, 0, z + dip))], 0.0013, mat, segments=5))
    return out


def outline(hw, hd, r, side=10, corner=4, bow=0.0):
    """A rounded rectangle seen from above, counterclockwise, starting in the middle of the front. bow: how far the sides curve inward."""
    pts = []
    for cx, cy, a0, L, dx, dy in ((hw, -hd, -90, 2 * (hw - r), 1, 0), (hw, hd, 0, 2 * (hd - r), 0, 1), (-hw, hd, 90, 2 * (hw - r), -1, 0), (-hw, -hd, 180, 2 * (hd - r), 0, -1)):
        nx, ny = dy, -dx                                    # outward from this side
        sx, sy = (cx - dx * (2 * (hw - r) + r), cy) if dx else (cx, cy - dy * (2 * (hd - r) + r))
        for i in range(1, side): t = i / side; q = bow * (1 - (2 * t - 1) ** 2); pts.append((sx + dx * L * t - nx * q, sy + dy * L * t - ny * q))
        ox, oy = cx - math.copysign(r, cx), cy - math.copysign(r, cy)
        for i in range(corner + 1): a = math.radians(a0 + 90 * i / corner); pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def band(name, rings, mat, out=0.0008, thick=0.0010, role="shell"):
    """A strip of tape or piping laid on top of a shade: the shade's own rows, pushed out a little."""
    P = np.array(rings, float); c = P.mean(1, keepdims=True); d = P - c; d[..., 2] = 0; d /= np.linalg.norm(d, axis=2, keepdims=True); return shell(name, P + d * out, mat, thick=thick, wrap=True, role=role)


def fuse(name, objs):
    """join(), after giving every part texture coordinates. Parts without any would lose them in the join."""
    for o in objs:
        if not o.data.uv_layers: world_uv(o)
    return join(name, objs)


def rod(name, points, radii, mat, segments=8, role="dynamic", caps=True):
    """tube() without extra steps between the points, for small round bars."""
    P = [Vector(p) for p in points]; bm = bmesh.new(); L = []; x = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); r = radii[i] if isinstance(radii, (list, tuple)) else radii
        L.append([bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in (2 * math.pi * k / segments for k in range(segments))])
    for a, b in zip(L, L[1:]):
        for k in range(segments): bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
    if caps: bm.faces.new(L[0][::-1]); bm.faces.new(L[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, 50); world_uv(o); return o


def prism(name, sections, mat, r=0.003, corner=3, role="shell", angle=30, side=1):
    """A solid with a rounded rectangular plan. sections: (z, half width, half depth[, corner radius]) from bottom to top."""
    bm = bmesh.new(); L = [[bm.verts.new((x, y, s[0])) for x, y in outline(s[1], s[2], s[3] if len(s) > 3 else r, side=side, corner=corner)] for s in sections]; n = len(L[0])
    for a, b in zip(L, L[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, angle); world_uv(o); return o


def square_shade(profile, mat, r=0.006, side=6, bow=0.0, corner=3, depth=None, thick=0.0012):
    """Rows of points for a four-sided shade. profile: (z, half width) from bottom to top. Returns the shade and its rows."""
    P = [[(x, y, z) for x, y in outline(w, w if depth is None else depth(z, w), r, side=side, corner=corner, bow=bow * w)] for z, w in profile]; return shell("shade", P, mat, thick=thick, wrap=True, angle=42), P


def curve(points, steps):
    """A smooth line of (a, b) pairs through points, for profiles."""
    out = []; n = len(points)
    for i in range(steps + 1):
        t = i / steps * (n - 1); k = min(int(t), n - 2); u = t - k; p = [points[max(0, min(n - 1, k + d))] for d in (-1, 0, 1, 2)]
        out.append(tuple(0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * u + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * u * u + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * u ** 3) for c in (0, 1)))
    return out
