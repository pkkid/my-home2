"""An empty basket of black coated wire that hangs on the tool rail by two clips."""
from garagekit import *


def build():
    w, d, h = 0.60, 0.150, 0.155; x = w / 2; y0, y1 = -d, -0.0165; z0, z1 = 0.0, 0.140; M = "metal-black-powder"; kw = dict(role="dynamic"); p = []; r = 0.0013
    for z, q in ((z1, 0.0028), (z0 + 0.0028, 0.0022)): p.append(pipe([(-x + 0.003, y0 + 0.003, z), (x - 0.003, y0 + 0.003, z), (x - 0.003, y1, z), (-x + 0.003, y1, z)], q, M, bend=0.012, segments=8, closed=True, **kw))
    for z in (0.034, 0.066, 0.100): p.append(pipe([(-x + 0.003, y0 + 0.003, z), (x - 0.003, y0 + 0.003, z), (x - 0.003, y1, z), (-x + 0.003, y1, z)], r, M, bend=0.012, segments=5, steps=3, closed=True, **kw))
    n = 17
    for k in range(1, n): u = -x + w * k / n; p.append(pipe([(u, y0 + 0.0045, z1), (u, y0 + 0.0045, 0.0040), (u, y1 - 0.0015, 0.0040), (u, y1 - 0.0015, z1)], r, M, bend=0.004, segments=5, steps=2, **kw))
    for k in range(1, 4):
        v = y0 + (y1 - y0) * k / 4; p.append(pipe([(-x + 0.0045, v, z1), (-x + 0.0045, v, 0.0062), (x - 0.0045, v, 0.0062), (x - 0.0045, v, z1)], r, M, bend=0.004, segments=5, steps=2, **kw))
    for s in (-1, 1): p += rail_clip(s * 0.215, 0.119, y=-0.0135) + [pipe([(s * 0.215 - 0.012, -0.016, 0.106), (s * 0.215 - 0.012, y1 - 0.004, 0.098), (s * 0.215 + 0.012, y1 - 0.004, 0.098), (s * 0.215 + 0.012, -0.016, 0.106)], 0.0022, M, bend=0.004, segments=6, **kw)]
    fuse("basket", p, "dynamic")
