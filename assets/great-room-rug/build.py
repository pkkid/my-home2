"""Ivory rug with a worn blue gray floral field and a wide border."""
from cellarkit import *


def build():
    W, D = 2.44, 3.05; X = [-W / 2, -W / 2 + .003, -W / 2 + .008, *np.linspace(-W / 2 + .03, W / 2 - .03, 32), W / 2 - .008, W / 2 - .003, W / 2]; Y = [-D / 2, -D / 2 + .003, -D / 2 + .008, *np.linspace(-D / 2 + .03, D / 2 - .03, 40), D / 2 - .008, D / 2 - .003, D / 2]
    up = lambda x, y: (lambda e: .0005 if e < 1e-6 else .0045 if e < .004 else .0066 + .0008 * noise.noise(Vector((x * 4, y * 4, 1))))(min(W / 2 - abs(x), D / 2 - abs(y))); o = sheet_of("rug", [[(x, y, up(x, y)) for x in X] for y in Y], "rug-great-room-floral"); uv = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops: c = o.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (c.x / W * .998 + .5, c.y / D * .998 + .5)
