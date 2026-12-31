"""A tall black steel cabinet with two doors in the style of the wall cabinets, on a recessed plinth. Stays closed."""
from garagekit import *


def build():
    w, h, d = 0.86, 1.85, 0.46; y1 = d / 2; yb = -d / 2 + 0.0297; x = w / 2; z0 = 0.075
    parts = [box("body", (-x, yb, z0), (x, y1, h), BLACK, bevel=0.0022), box("plinth", (-x + 0.012, yb + 0.030, 0.012), (x - 0.012, y1 - 0.01, z0 + 0.002), BLACK, bevel=0.002)] + [turned([(0, 0), (0.021, 0), (0.022, 0.002), (0.022, 0.008), (0.010, 0.011), (0.006, 0.011), (0.006, 0.020)], (a * (x - 0.05), b, 0), (0, 0, 1), "plastic-black-satin", 18) for a in (-1, 1) for b in (yb + 0.055, y1 - 0.04)]
    parts += steel_door(-x + 0.003, -0.0008, z0 + 0.004, h - 0.004, yb, -1) + steel_door(0.0008, x - 0.003, z0 + 0.004, h - 0.004, yb, 1) + lock((0.064, yb - 0.0219, 0.92))
    fuse("cabinet", parts, "shell")
