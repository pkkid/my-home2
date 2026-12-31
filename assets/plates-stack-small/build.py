"""Seven white dessert plates in a stack."""
from tableware import *


P = [(0, 0.0040), (0.047, 0.0040), (0.050, 0.0), (0.054, 0.0), (0.056, 0.0040), (0.070, 0.0105), (0.0915, 0.0165), (0.0930, 0.0178), (0.0915, 0.0190), (0.069, 0.0135), (0.056, 0.0078), (0, 0.0074)]


def build(): fuse("plates", [turned(P, (0.001 * math.sin(k * 1.9), 0.001 * math.cos(k * 2.3), 0.0058 * k), (0, 0, 1), "ceramic-white", 40, 60, role="dynamic") for k in range(7)], "dynamic")
