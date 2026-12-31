"""Lacquered drawer units: sides, top, plinth, and drawer fronts between the sides, each with a shallow bent cut-out as its handle."""
import sys
from bl.common import *
from famkit import *

GRAY, W, D, T = "paint-furniture-graphite", 0.36, 0.58, 0.0145


def front(x0, x1, z0, z1, y, seed, thick=0.016):
    """A drawer front. The cut-out is 122 mm wide and 13 mm deep with soft corners."""
    c, a, b, d = (x0 + x1) / 2, 0.061, 0.047, 0.0130; dip = []
    for p, q, s in (((-a - 0.006, 0), (-b, -d), 7), ((b, -d), (a + 0.006, 0), 7)):
        for i in range(s + 1): t = i / s; k = t * t * (3 - 2 * t); dip.append((c + p[0] + (q[0] - p[0]) * t, z1 + p[1] + (q[1] - p[1]) * k))
    pts = [(x0, z0), (x1, z0), (x1, z1)] + dip[::-1] + [(x0, z1)]; e = 0.0011; n = len(pts); bm = bmesh.new()
    V = [Vector(p) for p in pts]; nor = []
    for i in range(n): u, w = (V[i] - V[i - 1]).normalized(), (V[(i + 1) % n] - V[i]).normalized(); m = Vector((u.y + w.y, -u.x - w.x)); nor.append(m / max(0.5, 1 + u.dot(w)))
    R = [[bm.verts.new((p.x - q.x * i, yy, p.y - q.y * i)) for p, q in zip(V, nor)] for i, yy in ((0, y + thick), (0, y + e), (e * 0.3, y + e * 0.3), (e, y))]
    for A, B in zip(R, R[1:]):
        for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bm.faces.new(R[-1]); bm.faces.new(R[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("front"); bm.to_mesh(me); bm.free(); o = add("front", me, GRAY); harden(o, 40); world_uv(o)
    for l in o.data.uv_layers[0].data: l.uv.x += 0.37 * seed; l.uv.y += 0.61 * seed
    return o


def unit(h, fronts, cover=False, pulls=False):
    """pulls: the top drawer is a part of its own, with a box behind its front."""
    x, y0, y1, g = W / 2, -D / 2, D / 2, 0.0022; parts = [box("side", (s * x, y0 + 0.001, 0), (s * (x - T), y1, h - (0.018 if cover else 0)), GRAY, bevel=0.0009) for s in (-1, 1)]
    parts.append(box("top", (-x if cover else -x + T, y0 if cover else y0 + 0.020, h - 0.018), (x if cover else x - T, y1, h), GRAY, bevel=0.0009)); inner = x - T - 0.0016; z = h - (0.018 + g if cover else 0.0045)
    parts.append(box("back", (-x + T, y1 - 0.008, 0.02), (x - T, y1 - 0.003, h - 0.018), GRAY, bevel=0)); total = sum(fronts); room = z - 0.0155 - g * (len(fronts) - 1); shut = z - fronts[0] / total * room - g if pulls else h - 0.018
    parts.append(box("dark", (-x + T, y0 + 0.032, 0.004), (x - T, y0 + 0.034, shut), "backing-black", bevel=0)); own = None
    if pulls: parts.append(box("under", (-x + T, y0 + 0.032, shut - 0.004), (x - T, y1 - 0.008, shut), GRAY, bevel=0))
    for i, f in enumerate(fronts):
        k = f / total * room; parts.append(front(-inner, inner, z - k, z, y0, i + 1)); own = parts.pop() if pulls and not i else own; z -= k + g
        parts.append(box("rail", (-inner, y0 + 0.019, z + g - 0.020 + k), (inner, y0 + 0.031, z + k - 0.006 + g), "backing-black", bevel=0)) if i else None
    parts.append(box("plinth", (-x + T, y0 + 0.004, 0), (x - T, y0 + 0.018, 0.0135), GRAY, bevel=0.0009)); parts = [p for p in parts if p]
    if own:
        from drawer import things, tray
        fuse("drawer", [own, *tray(2 * inner - 0.018, 0.50, 0.078, y0 + 0.016, shut + 0.008, GRAY), *things((0, y0 + 0.24, shut + 0.017))])["role"] = "dynamic"
    return fuse("drawer-unit", parts)
