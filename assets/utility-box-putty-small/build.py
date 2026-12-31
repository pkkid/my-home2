"""Small gray beige box with a screwed lid and a cable that leaves it at the bottom. The back is at y=0."""
from bl.common import *
from porchkit import *


def build():
    m = "enamel-putty-outdoor"; p = [prism("box", [(0, 0.056, 0.062, 0.005), (0.0420, 0.055, 0.061, 0.005)], m, wall=True, center=(0, 0.008)), prism("lid", [(0.0400, 0.060, 0.066, 0.006), (0.0520, 0.060, 0.066, 0.006), (0.0550, 0.057, 0.063, 0.005)], m, wall=True, center=(0, 0.008))]
    for s in (-1, 1): p += screw((s * 0.046, -0.0550, 0.008), (0, -1, 0), 0.0045, "metal-aluminum-satin", role="shell")
    p.append(rod("cable", bend([(0.020, -0.020, -0.050), (0.020, -0.020, -0.062), (0.026, -0.014, -0.070), (0.036, -0.006, -0.0705), (0.050, -0.0035, -0.0700)], 4), 0.0034, "rubber-black", 8)); fuse("box", p)
