"""Small rounded gray box under the meter, with a short pipe up to the meter box and a longer one down to the ground. The back is at y=0, the origin at the lower end."""
from bl.common import *
from porchkit import *


def build():
    g = "enamel-gray-outdoor"; z = 0.520; p = [prism("box", [(0, 0.052, 0.083, 0.016), (0.0600, 0.052, 0.083, 0.016), (0.0620, 0.050, 0.081, 0.015)], g, wall=True, center=(0, z), corner=6), prism("lid", [(0.0610, 0.055, 0.086, 0.018), (0.0690, 0.055, 0.086, 0.018), (0.0740, 0.051, 0.082, 0.016), (0.0750, 0.046, 0.077, 0.014)], g, wall=True, center=(0, z), corner=6)]
    for s in (-1, 1): p += screw((0, -0.0750, z + s * 0.066), (0, -1, 0), 0.0045, "metal-aluminum-satin", role="shell")
    for a, b in ((0.0, z - 0.080), (z + 0.080, 0.750)): p.append(place(turned("pipe", [(0.0135, a), (0.0135, b)], g, 20), (0, -0.032, 0)))
    for a in (z - 0.108, z + 0.080): p.append(place(turned("hub", [(0.0135, a), (0.0180, a + 0.002), (0.0190, a + 0.004), (0.0190, a + 0.024), (0.0180, a + 0.026), (0.0135, a + 0.028)], g, 24), (0, -0.032, 0)))
    fuse("box", p)
