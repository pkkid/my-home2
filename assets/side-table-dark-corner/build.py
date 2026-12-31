"""Small corner table: a thick top of rustic dark planks, square black legs set in from the edge that lean out a little, black aprons, a thin plank shelf."""
from bl.common import *
from tablekit import *


def plank(name, lo, hi, row, shift, seed=1, bevel=0.0035):
    """One plank along x that uses one row of the plank texture, with end grain on its ends."""
    o = box(name, lo, hi, "wood-plank-dark", bevel=bevel); me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); yc, zc = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2; mid = (row + 0.5) / 12
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i]))
        for l in p.loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co
            uv.data[l].uv = (c.y / 2 + shift, 0.5 / 12 + (c.z - zc) / 2) if n == 0 else (c.x / 2 + shift, mid + ((c.y - yc) if n == 2 else (c.z - zc) * 0.98) / 2 * (1 if p.normal[n] > 0 else -1))
    return o


def build():
    W, D, H, T = 0.335, 0.210, 0.650, 0.045; parts = []; ys = [-D, -0.072, 0.066, D]
    for k, row in enumerate((4, 9, 2)): parts.append(plank("top", (-W + (0.0008 if k == 1 else 0), ys[k] + (0.0004 if k else 0), H - T), (W - (0.0012 if k == 1 else 0), ys[k + 1] - (0.0004 if k < 2 else 0), H - (0.0005 if k == 1 else 0)), row, 0.13 + 0.31 * k))
    fuse("top", parts); legs = []; x, y, z = 0.262, 0.150, H - T; lean = 0.022
    for sx in (-1, 1):
        for sy in (-1, 1): legs.append(ground(bar("leg", [(sx * (x + lean), sy * (y + lean * 0.6), 0), (sx * x, sy * y, z)], 0.038, 0.038, "paint-black-wood", r=0.003, ease=0.0015, seed=sx + 3 * sy)))
    for sy in (-1, 1): legs.append(board("apron", (-x, sy * y - 0.009, z - 0.062), (x, sy * y + 0.009, z), "paint-black-wood", "x", 5 + sy))
    for sx in (-1, 1): legs.append(board("apron", (sx * x - 0.009, -y, z - 0.062), (sx * x + 0.009, y, z), "paint-black-wood", "y", 8 + sx))
    h = 0.150; k = 1 - h / z; bx, by = x + lean * k, y + lean * 0.6 * k
    for sy in (-1, 1): legs.append(board("rail", (-bx, sy * by - 0.009, h - 0.032), (bx, sy * by + 0.009, h), "paint-black-wood", "x", 11 + sy))
    fuse("frame", legs); parts = []
    for k, row in enumerate((7, 5)): parts.append(plank("shelf", (-bx - 0.012, (-0.1395, 0.0005)[k], h), (bx + 0.012, (-0.0005, 0.1395)[k], h + 0.018), row, 0.4 + 0.2 * k, bevel=0.002))
    fuse("shelf", parts)
