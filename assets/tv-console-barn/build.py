"""Farmhouse TV console: plank top, a deep apron with a black steel track under it, a sliding barn door at each end, and an open middle
with a shelf and a short divider. Doors are separate objects that slide toward the middle."""
import math
import bmesh
from bl.common import *
from boards import board, planks

M = "wood-plank-rustic"; W, H, TOP = 1.95, 0.711, 0.045       # 28 in tall, from the owner. The other heights are measured in the owner's photo
OPEN = 0.440                                                   # half the width of the open middle
DECK, SHELF, APRON = 0.082, 0.385, 0.552                       # top of the bottom, top of the shelf, underside of the apron
FRONT, BACK = -0.195, 0.2125


def put(o, at, turn=None):
    if turn: o.data.transform(turn)
    o.location = at; return apply_transform(o)


def bolt(x, z, y, r=0.0065, h=0.0035):
    o = lathe("bolt", [(0, 0), (r * 0.72, 0), (r, h * 0.45), (r, h)], "metal-black-powder", segments=10); return put(o, (x, y - h, z), Matrix.Rotation(math.radians(-90), 4, "X") @ Matrix.Scale(1, 4))


def clip(o, lo, hi):
    """Trims a slanted board to a rectangle seen from the front."""
    bm = bmesh.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.active
    for co, no in (((lo[0], 0, 0), (-1, 0, 0)), ((hi[0], 0, 0), (1, 0, 0)), ((0, 0, lo[1]), (0, 0, -1)), ((0, 0, hi[1]), (0, 0, 1))):
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)["geom_cut"]
        edges = [e for e in cut if isinstance(e, bmesh.types.BMEdge)]
        if edges: bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); harden(o, 40); return o


def door(name, x0, x1, side, seed):
    z0, z1, f, S = 0.055, 0.558, -0.2115, 0.064; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; mid = f + 0.006
    parts = planks("panel", (x0 + 0.004, f + 0.011, z0 + 0.004), (x1 - 0.004, f + 0.0215, z1 - 0.004), M, [[8, 3, 5, 10], [5, 6, 8, 7]][seed % 2], along="z", face="-y", seed=seed, every=0.4, gap=0.0016, edge=0.0014)
    b = lambda size, at, row, axis="x", s=0, **k: parts.append(board("frame", size, at, M, row=row, axis=axis, face="-y", u=0.37 * s + seed * 0.21, seed=seed * 10 + s, every=k.pop("every", 0.16), edge=0.002, **k))
    b((z1 - z0, S, 0.0125), (x0 + S / 2, mid, cz), 6 - seed % 2, "z", 1); b((z1 - z0, S, 0.0125), (x1 - S / 2, mid, cz), 10, "z", 2)
    b((x1 - x0 - 2 * S - 0.0008, S, 0.0125), (cx, mid, z1 - S / 2), 9 - 3 * (seed % 2), "x", 3); b((x1 - x0 - 2 * S - 0.0008, S, 0.0125), (cx, mid, z0 + S / 2), 8, "x", 4)
    lo, hi = (x0 + S + 0.0004, z0 + S + 0.0004), (x1 - S - 0.0004, z1 - S - 0.0004); a = math.atan2(hi[1] - lo[1], hi[0] - lo[0]) * side
    parts.append(clip(board("brace", (0.78, 0.06, 0.0119), (cx, mid + 0.0004, cz), M, row=2 if seed % 2 else 5, axis=(math.cos(a), 0, math.sin(a)), face="-y", u=0.5 * seed, seed=seed * 10 + 7, every=0.2, edge=0.0018), lo, hi))
    for x in (x0 + S / 2, x1 - S / 2):                          # strap hangers with a wheel that runs on the track
        parts.append(box("strap", (x - 0.0125, f - 0.0032, z1 - 0.072), (x + 0.0125, f, 0.645), "metal-black-powder", bevel=0.0012))
        w = lathe("wheel", [(0, 0), (0.0135, 0), (0.0145, 0.001), (0.0145, 0.0022), (0.012, 0.0028), (0.012, 0.0056), (0.0145, 0.0062), (0.0145, 0.008), (0, 0.008)], "metal-black-powder", segments=20); parts.append(put(w, (x, f + 0.0002, 0.616), Matrix.Rotation(math.radians(-90), 4, "X")))
        parts += [bolt(x, 0.616, f - 0.0032), bolt(x, z1 - 0.02, f - 0.0032, 0.005), bolt(x, z1 - 0.054, f - 0.0032, 0.005)]
    o = join(name, parts); o["role"] = "dynamic"; c = Vector((cx, f, cz)); o.data.transform(Matrix.Translation(-c)); o.location = c; return o


def build():
    top = planks("top", (-W / 2, -0.205, H - TOP), (W / 2, 0.215, H), M, [6, 5, 10], widths=[1, 1.05, 0.95], every=0.075, edge=0.0032, gap=0.0006, seed=5)
    case = [board("apron", (1.91, H - TOP - APRON, 0.02), (0, FRONT + 0.01, (H - TOP + APRON) / 2), M, row=5, face="-y", every=0.09, edge=0.0024, seed=21, u=0.1),
            board("base", (1.91, 0.079, 0.02), (0, FRONT + 0.01, 0.0395), M, row=8, face="-y", every=0.1, edge=0.0024, seed=22, u=0.6)]
    for s in (-1, 1):
        x = s * 0.955
        case += planks("side", (min(x, x - s * 0.018), -0.1848, 0.0), (max(x, x - s * 0.018), BACK, H - TOP + 0.0005), M, [[1, 7, 8, 2], [9, 0, 5, 7]][s > 0], along="y", face="x" if s > 0 else "-x", every=0.3, seed=30 + s, gap=0.001)
        case.append(board("post", (APRON - 0.079, 0.045, 0.02), (s * 0.9325, -0.165 - 0.001, (APRON + 0.079) / 2), M, row=8, axis="z", face="-y", every=0.3, seed=40 + s))
        case += planks("wall", (min(s * OPEN, s * (OPEN + 0.02)), -0.186, DECK - 0.001), (max(s * OPEN, s * (OPEN + 0.02)), 0.2, H - TOP + 0.0005), M, [[3, 9, 10], [2, 8, 6]][s > 0], along="y", face="-x" if s > 0 else "x", every=0.3, seed=50 + s, gap=0.0005)
        a, b = sorted((s * (OPEN + 0.021), s * 0.936)); case.append(board("shelf-side", (b - a, 0.33, 0.02), ((a + b) / 2, 0.03, SHELF - 0.0165), M, row=9, every=0.4, seed=60 + s))
    case += planks("deck", (-0.936, FRONT + 0.0205, DECK - 0.018), (0.936, 0.2, DECK), M, [10, 7, 3], every=0.35, seed=70, gap=0.0006)
    case += planks("shelf", (-OPEN + 0.0004, -0.184, SHELF - 0.033), (OPEN - 0.0004, 0.2, SHELF), M, [6, 0, 9], widths=[1.1, 1, 1], every=0.09, seed=80, gap=0.0006, edge=0.0024)
    case.append(board("divider", (0.37, 0.167, 0.018), (0.165, 0.012, SHELF + 0.0835), M, row=2, axis="y", face="-x", every=0.4, seed=90)) 
    case += planks("back", (-0.95, 0.2, 0.004), (0.95, BACK, H - TOP - 0.0005), M, [8, 5, 1, 3], every=0.5, seed=95, gap=0.0004)
    join("console-top", top); join("console-body", case)
    steel = [box("track", (-0.94, -0.2105, 0.566), (0.94, -0.2045, 0.598), "metal-black-powder", bevel=0.0012)]
    for x in (-0.9, -0.45, 0.0, 0.45, 0.9):
        steel += [bolt(x, 0.582, -0.2105, 0.0075, 0.004), put(lathe("spacer", [(0.008, 0), (0.008, 0.011)], "metal-black-powder", segments=10), (x, -0.2055, 0.584), Matrix.Rotation(math.radians(-90), 4, "X"))]
    for s in (-1, 1): steel.append(box("stop", (min(s * 0.94, s * 0.928), -0.2125, 0.596), (max(s * 0.94, s * 0.928), -0.2025, 0.614), "metal-black-powder", bevel=0.002))
    t = join("console-track", steel)
    door("door-left", -0.948, -0.448, 1, 1); door("door-right", 0.448, 0.948, -1, 2)
