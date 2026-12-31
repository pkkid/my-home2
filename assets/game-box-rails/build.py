"""The box of the train game, standing on its edge like a book, with the lid to the front. The lid covers the tray down to a thin line at the back, and its picture is folded over the edges."""
from bl.common import *

W, D, ALL = 0.29, 0.055, 0.40


def build():
    lid = box("lid", (-W / 2, -D / 2, 0), (W / 2, D / 2 - 0.004, W), "print-game-rails", bevel=0.0012, role="dynamic")
    tray = box("tray", (-W / 2 + 0.002, D / 2 - 0.0045, 0.002), (W / 2 - 0.002, D / 2, W - 0.002), "paper-carton-white", bevel=0.0006, role="dynamic")
    uv = lid.data.uv_layers.active or lid.data.uv_layers.new()
    for p in lid.data.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); s = 1 if p.normal[n] > 0 else -1
        for l in p.loop_indices:
            c = lid.data.vertices[lid.data.loops[l].vertex_index].co; x, z = c.x, c.z - W / 2; f = c.y + D / 2 + (0 if n == 1 else W / 2 - s * (x if n == 0 else z))      # around the soft edge, not through it
            u, v = (x, z) if n == 1 else (s * (W / 2 + f), z) if n == 0 else (x, s * (W / 2 + f))
            uv.data[l].uv = (0.5 + u / ALL, 0.5 + v / ALL)
    flat = tray.data.uv_layers.active or tray.data.uv_layers.new()      # plain cardboard, in meters
    for p in tray.data.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); a, b = [i for i in range(3) if i != n]
        for l in p.loop_indices:
            c = tray.data.vertices[tray.data.loops[l].vertex_index].co; flat.data[l].uv = (c[a], c[b])
    join("game", [lid, tray])
