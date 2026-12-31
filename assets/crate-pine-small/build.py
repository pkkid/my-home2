"""A small open crate: two solid ends with a hand hole, slats along the sides and the bottom, nails."""
from bl.common import *

W, D, H = 0.38, 0.23, 0.165; END, SLAT = 0.017, 0.0085; WOOD, STEEL = "lumber-spruce", "steel-galvanized"


def board(lo, hi, u0, v0, along="x", bevel=0.0015):
    """A slat with the grain along it on all of its faces."""
    o = box("slat", lo, hi, WOOD, bevel=bevel); me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); a = "xyz".index(along); su, sv = material_spec(WOOD)["size_m"]
    for p in me.polygons:
        n = p.normal; k = max((i for i in range(3) if i != a), key=lambda i: abs(n[i])); b = 3 - a - k
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c[a] / su + u0, c[b] / sv + v0)
    return o


def build():
    P = []; w, d = W / 2, D / 2
    for s in (-1, 1):
        e = board((s * w, -d + SLAT, SLAT), (s * (w - END), d - SLAT, H), 0.4 + s * 0.3, 0.31, "y"); c = pillow_box("hand", (0.026, 0.085), 0.06, WOOD, crown=0, edge=0.002, corner=0.0125, cells=0.03); c.data.transform(Matrix.Translation((s * (w - END / 2), 0, H - 0.042)) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation((0, 0, -0.03)))
        m = e.modifiers.new("hand", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = c; apply(e); bpy.data.objects.remove(c); harden(e, 30); P.append(e)
        for k, (z0, z1) in enumerate(((SLAT + 0.002, 0.052), (0.059, 0.103), (0.110, H - 0.004))):
            P.append(board((-w, s * d, z0), (w, s * (d - SLAT), z1), 0.13 * k + 0.5 * (s > 0), 0.146 * k + 0.02))
            for x in (-1, 1):
                for z in (z0 + 0.012, z1 - 0.012): n = lathe("nail", [(0, 0.0009), (0.0016, 0.0007), (0.0021, 0)], STEEL, segments=8); n.data.transform(Matrix.Translation((x * (w - END / 2), s * d, z)) @ Matrix.Rotation(s * -math.pi / 2, 4, "X")); world_uv(n); P.append(n)
    for k in range(4): y = -d + k * (D + 0.004) / 4; P.append(board((-w, y, 0), (w, y + (D - 0.012) / 4, SLAT), 0.21 * k, 0.29 + 0.146 * k))
    return [join("crate", P)]
