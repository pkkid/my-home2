"""Slipper chair in the back corner."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


C = "fabric-coral-medallion"


def build():
    P = []; seat = lambda p: Vector((p.x, p.y, p.z + .012 * (1 - (p.x / .28) ** 2) * (1 - ((p.y + .05) / .33) ** 2) * (p.z > .35) + .002 * noise.noise(p * 9)))
    P.append(soft.block("seat", (-.28, -.35, .235), (.28, .25, .435), .034, C, step=.05, warp=seat)); world_uv(P[-1])
    def back(p): t = (p.z - .25) / .59; q = p.copy(); q.y += .10 * t + .010 * (1 - (p.x / .28) ** 2) * (p.y > .2); q.y -= .016 * math.sin(math.pi * min(1, max(0, t))) * (1 - (p.x / .28) ** 2) * (p.y < .2); return q
    P.append(soft.block("back", (-.28, .145, .25), (.28, .250, .84), .034, C, step=.05, warp=back)); world_uv(P[-1])
    for s in (-1, 1):
        for y, t in ((-.30, -.01), (.20, .045)): P.append(shapes.prism("leg", [(0, .014, .014, .002), (.24, .023, .023, .002)], "wood-ebony", center=(0, 0))); [setattr(v, "co", Vector((v.co.x + s * .235, v.co.y + y + t * (1 - v.co.z / .24), v.co.z))) for v in P[-1].data.vertices]
    fuse("chair", P)
