"""Three board game boxes with invented titles, stacked a little out of line."""
from bl.common import *
from famkit import *


def game(data, name, z, turn, at):
    """A lid that covers its box down to a thin line at the foot. The picture is folded over its edges."""
    w, d, h, X, Y = data.BOXES[name]; lid = box("lid", (-w / 2, -d / 2, 0.0035), (w / 2, d / 2, h), "print-game-boxes", bevel=0.0012, role="dynamic"); tray = box("tray", (-w / 2 + 0.0022, -d / 2 + 0.0022, 0), (w / 2 - 0.0022, d / 2 - 0.0022, 0.004), "paper-carton-white", bevel=0.0006, role="dynamic"); uv = lid.data.uv_layers.get("UVMap") or lid.data.uv_layers.new(name="UVMap"); cx, cy = X + h + w / 2, Y + h + d / 2
    for p in lid.data.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); s = 1 if p.normal[n] > 0 else -1
        for l in p.loop_indices:
            c = lid.data.vertices[lid.data.loops[l].vertex_index].co; f = h - c.z; u, v = (c.x, -c.y) if n == 2 else (c.x, (d / 2 + f) if s < 0 else -(d / 2 + f)) if n == 1 else (s * (w / 2 + f), -c.y); uv.data[l].uv = ((cx + u) / data.W, 1 - (cy + v) / data.H)
    o = fuse(name, [lid, tray]); o.data.transform(Matrix.Translation((*at, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")); return o, z + h


def build():
    data = load("materials/print-game-boxes/make.py"); P = []; z = 0.0
    for name, turn, at in (("tides", 0.6, (0, 0)), ("grove", -2.5, (0.006, -0.012)), ("comet", 4.0, (-0.012, -0.006))): o, z = game(data, name, z, turn, at); P.append(o)
    join("games", P)
