"""A round wall clock with a wide black frame, a plain white dial, and black hands."""
from garagekit import *


def hand(name, half, y, mat="metal-black-powder"):
    """A flat hand that points up, from its half outline [(height, half width), ...]."""
    o = plate([(w, z) for z, w in half] + [(-w, z) for z, w in half[::-1]], 0.0006, mat, 0, "xz", y - 0.0006, role="dynamic"); return o


def build():
    kw = dict(role="shell"); f = (0, -1, 0); O = (0, 0, 0)
    rim = [(0.182, 0), (0.1885, 0.003), (0.190, 0.008), (0.190, 0.018), (0.1880, 0.0245), (0.1835, 0.0285), (0.1770, 0.0300), (0.1700, 0.0310), (0.1640, 0.0345), (0.1580, 0.0385), (0.1515, 0.0400), (0.1455, 0.0385), (0.1420, 0.0345), (0.1405, 0.0290), (0.1385, 0.0255), (0.1385, 0.0140)]
    o = turned(rim, O, f, "enamel-black-cabinet", 96, 40, **kw); back = turned([(0, 0.0005), (0.183, 0.0005)], O, f, "plastic-black-satin", 48, **kw); fuse("frame", [o, back])
    n = 72; r = 0.1395; dial = mesh("dial", [(r * math.sin(2 * math.pi * i / n), -0.0150, r * math.cos(2 * math.pi * i / n)) for i in range(n)], [tuple(range(n))], "clock-dial-arabic", fix=False)
    if dial.data.polygons[0].normal.y > 0: dial.data.flip_normals()
    uv = dial.data.uv_layers.new(name="UVMap")
    for l in dial.data.loops: c = dial.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (c.x / 0.29 + 0.5, c.z / 0.29 + 0.5)
    post = turned([(0.0032, 0.014), (0.0032, 0.0222), (0, 0.0226)], O, f, "metal-black-powder", 16, role="dynamic"); post.name = "post"
    spade = lambda z, s: [(z - 0.020 * s, 0.0020), (z - 0.010 * s, 0.0046 * s), (z, 0.0058 * s), (z + 0.010 * s, 0.0036 * s)]
    hub = lambda q, y: turned([(q, 0), (q, 0.0007), (q * 0.9, 0.0010), (0, 0.0010)], (0, y, 0), f, "metal-black-powder", 20, role="dynamic")
    fuse("hand-hour", [hand("h", [(-0.018, 0.0026), (0.030, 0.0022)] + spade(0.056, 1.05) + [(0.078, 0.0008)], -0.0168), hub(0.0072, -0.0168)]); fuse("hand-minute", [hand("m", [(-0.022, 0.0024), (0.055, 0.0019)] + spade(0.086, 0.85) + [(0.118, 0.0006)], -0.0188), hub(0.0062, -0.0188)])
    fuse("hand-second", [hand("s", [(-0.034, 0.0016), (-0.020, 0.0007), (0.120, 0.0004)], -0.0208), hub(0.0040, -0.0208)])
    glass = turned([(0, 0.0310), (0.06, 0.0304), (0.11, 0.0288), (0.1400, 0.0262)], O, f, "glass-clear", 48, 60, role="glass"); glass.name = "glass"; glass.visible_shadow = False
