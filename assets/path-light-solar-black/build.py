"""Solar path light: a flat cap with a solar cell under glass, a clear hourglass body held by a black strut on each side, a slim yellow glowing rod inside over a shiny white disc, and a stake."""
from bl.common import *
from porchkit import *

BLACK = "plastic-black-satin"


def build():
    H = 0.450; p = [turned("cap", [(0, H - 0.0225), (0.0420, H - 0.0225), (0.0440, H - 0.0310), (0.0585, H - 0.0310), (0.0625, H - 0.0285), (0.0645, H - 0.0190), (0.0650, H - 0.0080), (0.0640, H - 0.0040), (0.0615, H - 0.0018), (0.0560, H - 0.0010), (0.0540, H - 0.0018), (0.0535, H - 0.0042)], BLACK, 56)]
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((0.0537 * math.cos(a), 0.0537 * math.sin(a), H - 0.0040)) for a in (2 * math.pi * k / 48 for k in range(48))]); lay_ = bm.loops.layers.uv.new("UVMap")
    for l in f.loops: l[lay_].uv = (l.vert.co.x / 0.108 + 0.5, l.vert.co.y / 0.108 + 0.5)
    cell = finish("cell", bm, "solar-cell-dark", "shell", fix=False); top = turned("cover", [(0.0538, H - 0.0022), (0, H - 0.0018)], "glass-clear", 48, role="glass")
    zb, zt = 0.252, H - 0.0312; prof = [(0.0365, zb)] + [tuple(v) for v in bend([(0.0385, zb + 0.004), (0.0380, zb + 0.020), (0.0290, zb + 0.050), (0.0225, zb + 0.078), (0.0265, zb + 0.108), (0.0380, zb + 0.136), (0.0425, zt)], 5)]; g = [turned("body", prof, "glass-clear", 40, role="glass")]
    p.append(turned("base", [(0, zb - 0.0280), (0.0110, zb - 0.0280), (0.0140, zb - 0.0220), (0.0300, zb - 0.0100), (0.0410, zb - 0.0060), (0.0430, zb - 0.0035), (0.0430, zb + 0.0030), (0.0415, zb + 0.0045), (0.0395, zb + 0.0045), (0.0390, zb + 0.0010), (0, zb + 0.0010)], BLACK, 44)); p.append(turned("disc", [(0.0350, zb + 0.0011), (0.0350, zb + 0.0040), (0.0335, zb + 0.0054), (0.0120, zb + 0.0064), (0, zb + 0.0066)], "metal-aluminum-satin", 40))
    for s in (-1, 1): p.append(ribbon("strut", bend([(s * 0.0425, 0, zb - 0.004), (s * 0.0445, 0, zb + 0.030), (s * 0.0450, 0, zb + 0.080), (s * 0.0470, 0, zb + 0.130), (s * 0.0500, 0, zt + 0.002)], 3), 0.0085, 0.0032, BLACK, up=(0, 1, 0), bevel=0.0009))
    p.append(turned("holder", [(0.0075, zt + 0.002), (0.0075, zt - 0.0090), (0.0060, zt - 0.0110), (0, zt - 0.0110)], "enamel-white-outdoor", 20)); glow = rod("bulbs", [(0, 0, zt - 0.0108), (0, 0, zb + 0.022)], 0.0034, "bulb-warm", 12, role="light")
    p.append(turned("tip", [(0.0034, zb + 0.0225), (0.0042, zb + 0.0210), (0.0042, zb + 0.0060), (0, zb + 0.0055)], "enamel-white-outdoor", 12))
    # stake: a tube, and a cross-shaped point that starts just above the ground
    p.append(turned("tube", [(0.0085, 0.030), (0.0095, 0.031), (0.0095, zb - 0.0262)], BLACK, 24)); p.append(turned("joint", [(0.0095, 0.030), (0.0125, 0.0320), (0.0130, 0.0350), (0.0130, 0.0480), (0.0120, 0.0500), (0.0095, 0.0505)], BLACK, 24))
    for a in (0, math.pi / 2): p.append(place(slab("blade", [(-0.0110, 0.0350), (0.0110, 0.0350), (0.0085, 0.0), (-0.0085, 0.0)], -0.0011, 0.0011, BLACK, (0, 0, 1), 1, bevel=0.0003), spin=a + 0.4))
    fuse("light", p + [cell]); fuse("glass", g + [top])
