"""A light steel rail for tools along the wall: two grooves, screws, four black clips with two prongs each. Things hung on it are separate."""
from garagekit import *


HOOKS = (-1.075, -0.895, -0.665, -0.325, -0.075)


def build():
    L = 1.15; sec = [(0, -0.0425), (-0.004, -0.0425), (-0.010, -0.0395), (-0.0125, -0.0310), (-0.0125, -0.0170), (-0.0065, -0.0145), (-0.0065, 0.0145), (-0.0125, 0.0170), (-0.0125, 0.0310), (-0.010, 0.0395), (-0.004, 0.0425), (0, 0.0425)]
    rail = plate(soften(sec, 0.0022, 3), 2 * L - 0.008, "enamel-white-warm", 0.0006, "yz", -L + 0.004, angle=45); parts = [rail]
    for s in (-1, 1): parts.append(plate(soften([(y - (0.0012 if y < -0.001 else 0), z * 1.03) for y, z in sec], 0.0022, 3), 0.005, "plastic-black-satin", 0.001, "yz", s * L - (0.005 if s > 0 else 0), angle=45))
    parts += [screw((x, -0.0066, 0), (0, -1, 0), 0.0048, "metal-chrome-brushed") for x in (-1.05, -0.63, -0.21, 0.21, 0.63, 1.05)]
    fuse("rail", parts, "shell"); fuse("hooks", [fork_hook(x, 0.002, y=-0.0135, out=0.0865, gap=0.060 if x == HOOKS[0] else 0.022) for x in HOOKS], "dynamic")
