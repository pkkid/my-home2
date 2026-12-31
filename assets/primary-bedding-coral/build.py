"""What lies on the tan king bed: mattress with its fitted sheet and a coral cotton duvet, smoothed out. Built in the coordinates of the bed, then moved to its own middle."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


def build():
    top, foot, back = .600, -1.020, .980
    def warp(p): e = min(.955 - abs(p.x), p.y - foot, back - p.y); q = p.copy(); q.z += .0035 * noise.noise(Vector((p.x * 5, p.y * 5, 1))) * min(1, max(e, 0) / .03); return q
    m = soft.block("mattress", (-.945, foot, .320), (.945, back, top), .045, "fabric-white-blossom-gray", step=.085, warp=warp, skip=("-z",)); world_uv(m)
    for v in m.data.vertices:
        if v.co.y < .42: v.co.z -= .012 * (v.co.z > .5); v.co.x *= .990
    duvet("fabric-coral-twigs", .955, foot - .005, back, top, 2.52, 1.90, .560, 22000, [((-.99, -1.085, .05), (.99, 1.0, .36))], seed=3); middle()
