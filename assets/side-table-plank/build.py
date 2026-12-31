"""Small side table after the owner's photo: a thick knotty pine top under a dark walnut stain, flat black steel legs, and a lower shelf of the same boards."""
import bmesh, bpy
from bl.common import *

W, D, H, TOP = 0.71, 0.45, 0.62, 0.050
PINE, STEEL = "wood-pine-walnut", "metal-black-powder"


def slab(name, lo, hi, rows, edge, seed):
    """Boards glued edge to edge and sanded flat: no grooves, only the grain changes. rows: which texture row each board shows (of ten, the last is end grain)."""
    o = box(name, lo, hi, PINE, bevel=edge); me = o.data; n = len(rows); w = (hi[1] - lo[1]) / n; bm = bmesh.new(); bm.from_mesh(me)
    for i in range(1, n): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, lo[1] + i * w, 0), plane_no=(0, 1, 0))
    uv = bm.loops.layers.uv.verify(); S = 1.05; h = S / 10; pad = 0.003
    for f in bm.faces:
        c, m = f.calc_center_median(), f.normal; i = min(n - 1, max(0, int((c.y - lo[1]) / w))); base = S - (rows[i] + 1) * h + pad; end = abs(m.x) > 0.75
        for l in f.loops:
            x, y, z = l.vert.co
            if end: q = (y + 0.37 * seed, pad + (z - lo[2]))
            elif abs(m.y) > 0.75: q = (x + 0.21 * i * seed, base + (z - lo[2]))
            else: q = (x + 0.21 * i * seed + (0.4 if m.z < 0 else 0), base + (y - lo[1] - i * w) * min(1, (h - 2 * pad) / w))
            l[uv].uv = (q[0] / S, q[1] / S)
    bm.to_mesh(me); bm.free(); return o


def build():
    slab("top", (-W / 2, -D / 2, H - TOP), (W / 2, D / 2, H), [2, 5, 3, 0, 4], 0.0055, 1)
    zs = 0.165; slab("shelf", (-W / 2 + 0.062, -D / 2 + 0.030, zs - 0.028), (W / 2 - 0.062, D / 2 - 0.030, zs), [6, 1, 7, 8], 0.0040, 3)
    steel, z = [], H - TOP + 0.0002; lx, ly = 0.012, 0.064                       # flat bar, its broad side toward the ends of the table
    for sx in (-1, 1):
        a = sx * (W / 2 - 0.052)
        for sy in (-1, 1):
            b = sy * (D / 2 - 0.024 - ly / 2)
            steel += [box("leg", (a - lx / 2, b - ly / 2, 0.003), (a + lx / 2, b + ly / 2, z), STEEL, bevel=0.0018), box("side", (min(a, a - sx * 0.036), min(b + sy * (ly / 2 - 0.010), b + sy * ly / 2), 0.003), (max(a, a - sx * 0.036), max(b + sy * (ly / 2 - 0.010), b + sy * ly / 2), z), STEEL, bevel=0.0018), box("foot", (a - 0.006, b - 0.026, 0), (a + 0.006, b + 0.026, 0.0035), "rubber-black", bevel=0.001)]
        steel += [box("rail", (a - lx / 2, -D / 2 + 0.030, z - 0.030), (a + lx / 2, D / 2 - 0.030, z - 0.0004), STEEL, bevel=0.0018), box("bar", (min(a, a - sx * 0.030), -D / 2 + 0.034, zs - 0.0340), (max(a, a - sx * 0.030), D / 2 - 0.034, zs - 0.0284), STEEL, bevel=0.0015)]
    join("frame", steel)
