"""Dark bronze towel ring with a teal hand towel."""
from lowerkit import *
import bathkit as B
import numpy as np


M = "metal-bronze-dark"


def build():
    p = [B.turned("foot", [(.030, 0), (.030, .004), (.026, .008), (.012, .014), (.010, .032), (.014, .038), (.012, .050), (0, .054)], M, 32, toward=(0, -1, 0))]; r, y = .073, -.042
    p.append(B.rod("ring", [(r * math.sin(a), y, -.080 + r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 41)], .0048, M, 10, caps=False)); fuse("ring", p); q = B.towel("t", .125, .26, .22, (0, y, -.080 - r), "towel-terry-teal", seed=4, cols=22, r=0.009)
    for o in q:                                    # gathered where it passes through the ring, wider below
        for v in o.data.vertices: d = max(0, -.153 - v.co.z); k = 0.80 + 0.70 * min(1, d / 0.24) ** 0.7; v.co.x *= k; v.co.y += 0.007 * math.sin(v.co.x * 75) * max(0.25, 1 - d / 0.3)
    fuse("towel", q)
