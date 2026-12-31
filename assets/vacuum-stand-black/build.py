"""The charging stand of the stick vacuum: a flat foot, a silver post, and the box that holds the machine."""
from garagekit import *


def build():
    D = dict(role="dynamic"); p = [plate(rrect(-0.130, -0.098, 0.130, 0.172, [0.022, 0.022, 0.030, 0.030], 7), 0.017, "plastic-black-satin", 0.005, "xy", 0, segments=3, **D), plate(rrect(-0.114, -0.084, 0.114, 0.040, 0.012, 5), 0.0012, "rubber-black", 0.0005, "xy", 0.0165, **D)]
    p.append(turned(soften([(0.028, 0), (0.028, 0.012), (0.0165, 0.020), (0.0165, 0.030)], 0.003, 3, closed=False), (0, 0.150, 0.015), (0, 0, 1), "plastic-black-satin", 28, **D)); p.append(rod((0, 0.150, 0.020), (0, 0.150, 0.790), 0.0135, "metal-aluminum-satin", 24, **D))
    p.append(plate(rrect(-0.044, 0.700, 0.044, 0.985, 0.016, 5), 0.048, "plastic-black-satin", 0.009, "xz", 0.126, segments=3, **D))      # behind the battery
    for s in (-1, 1): p.append(plate(rrect(0.095, 0.770, 0.135, 0.850, 0.010, 4), 0.006, "plastic-black-satin", 0.002, "yz", s * 0.0385 - 0.003, **D))
    p.append(box("lip", (-0.036, 0.060, 0.768), (0.036, 0.132, 0.776), "plastic-black-satin", bevel=0.002, **D)); fuse("stand", p, "dynamic")
