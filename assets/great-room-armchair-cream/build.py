"""Cream lounge chair that belongs to the deep sofa: round padded shell, one plump seat, one back cushion, tapered pale wood legs."""
import loungekit as lk
from shapes import *
F, W = "fabric-suede-cream", "wood-maple"


def build():
    b = [lk.pad("rail", (-.36, -.42, .130), (.36, .28, .300), .03, F, 500, puff=.005), lk.pad("rear", (-.44, .27, .130), (.44, .455, .730), .075, F, 1300, puff=.014, soft_=.006, shape=lambda p: Vector((p.x, p.y + .05 * max(0, p.z - .35), p.z)))]
    for s in (-1, 1): b.append(lk.pad("arm", (min(s * .335, s * .495), -.44, .130), (max(s * .335, s * .495), .43, .610), .070, F, 1400, puff=.016, soft_=.006, seed=3 + s))
    for i, o in enumerate(b): o.name = f"b-{i}"
    join("chair-frame", b); c = lk.seat(-.332, .332, -.455, .28, .290, .470, F, 2800, crown=.05, seed=4, slack=.045, wrinkle=.010) + lk.back(0, .325, .400, .150, (.165, .455), 15, F, 2800, seed=8, puff=.06, slack=.06, welt=.0038, wall=.30)
    for i, o in enumerate(c): o.name = f"c-{i}"
    join("chair-cushions", c); legs = []
    for x in (-1, 1):
        for y in (-1, 1): o = ground(turned_leg(x * .38, y * .35)); world_uv(o); legs.append(o)
    fuse("chair-legs", legs)


def turned_leg(x, y):
    o = turned("leg", [(0, 0), (.0125, 0), (.0140, .002), (.021, .14), (0, .14)], W, segments=18); s = Vector((x, y, 0)).normalized(); o.data.transform(Matrix.Translation((x + s.x * .02, y + s.y * .02, 0)) @ Matrix.Shear("XY", 4, (-s.x * .14, -s.y * .14))); return o
