"""The wall hook that holds a ukulele by its head: a small wooden block with two soft arms. Origin: middle of its back, on the wall."""
from kidkit import *


def build():
    parts = [prism("block", [(0, 0.0195, 0.0390), (0.002, 0.0210, 0.0405), (0.012, 0.0210, 0.0405), (0.0145, 0.0190, 0.0385)], "wood-pine-honey", 0.004, wall=True, center=(0, 0))]
    for s in (-1, 1): parts.append(rod("yoke", bend([(0, -0.0130, 0.008), (s * 0.014, -0.026, 0.003), (s * 0.0262, -0.045, 0.0), (s * 0.0262, -0.080, 0.001), (s * 0.0262, -0.092, 0.010)], 4), 0.0046, "rubber-black", 8))
    for z in (-0.028, 0.028): parts += screw((0, -0.0144, z), (0, -1, 0), 0.0035, "metal-nickel")
    fuse("hook", parts)
