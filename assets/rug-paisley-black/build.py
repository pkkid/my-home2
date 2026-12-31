"""Black wool rug with a paisley pattern in tan and green."""
from cellarkit import *


def build():
    W, D = 2.3, 1.6; X = [-W / 2, -W / 2 + 0.003, -W / 2 + 0.008, *np.linspace(-W / 2 + 0.03, W / 2 - 0.03, 40), W / 2 - 0.008, W / 2 - 0.003, W / 2]; Y = [-D / 2, -D / 2 + 0.003, -D / 2 + 0.008, *np.linspace(-D / 2 + 0.03, D / 2 - 0.03, 28), D / 2 - 0.008, D / 2 - 0.003, D / 2]
    up = lambda x, y: (lambda e: 0.0005 if e < 1e-6 else 0.0062 if e < 0.004 else 0.0086 + 0.0010 * noise.noise(Vector((x * 5, y * 5, 1))))(min(W / 2 - abs(x), D / 2 - abs(y))); o = sheet_of("rug", [[(x, y, up(x, y)) for x in X] for y in Y], "rug-paisley-black"); uv = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops: c = o.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (c.x / W * 0.998 + 0.5, c.y / D * 0.998 + 0.5)
