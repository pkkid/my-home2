"""Flat solar light that lies in the ground beside the driveway: a brushed steel rim, a clear cover, a solar cell in the middle, and a thin ring of light around it that shines up. All lights of a layer are equally bright, so the ring is narrow: it gives a sixth of what a path light gives."""
from bl.common import *
from porchkit import *


def build():
    p = [turned("rim", [(0.0590, 0.0), (0.0590, 0.0070), (0.0575, 0.0105), (0.0540, 0.0130), (0.0480, 0.0150), (0.0455, 0.0150), (0.0445, 0.0140), (0.0445, 0.0105)], "metal-aluminum-satin", 40)]
    p.append(turned("bowl", [(0.0446, 0.0106), (0.0425, 0.0102), (0.0415, 0.0096), (0.0290, 0.0096), (0.0280, 0.0112), (0.0262, 0.0112)], "enamel-white-outdoor", 36))
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((0.0264 * math.cos(a), 0.0264 * math.sin(a), 0.0110)) for a in (2 * math.pi * k / 32 for k in range(32))]); uv = bm.loops.layers.uv.new("UVMap")
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.108 + 0.5, l.vert.co.y / 0.108 + 0.5)
    p.append(finish("cell", bm, "solar-cell-dark", "shell", fix=False)); a = 0.65                # three screws in the rim
    for k in range(3): p.append(place(turned("screw", [(0.0026, -0.001), (0.0026, 0.0008), (0.0018, 0.0013), (0, 0.0013)], "metal-aluminum-satin", 10), (0.0512 * math.cos(a + k * 2.0944), 0.0512 * math.sin(a + k * 2.0944), 0.0141)))
    turned("bulbs", [(0.0372, 0.0094), (0.0370, 0.0112), (0.0338, 0.0112), (0.0336, 0.0094)], "bulb-warm", 36, role="light")
    fuse("light", p); turned("cover", [(0.0446, 0.0134), (0.0300, 0.0140), (0, 0.0142)], "glass-clear", 36, role="glass")
