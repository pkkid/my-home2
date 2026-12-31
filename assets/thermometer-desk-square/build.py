"""A small square room thermometer that leans back on its foot: a black frame around a gray display with two rows of digits."""
from bl.common import *
from famkit import *

ON = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcfgd"}


def digit(c, x, z, h, w=0.0011):
    """Seven thin bars. x, z: lower left corner."""
    W = h * 0.52; m = h / 2; g = 0.0002; bars = {"a": (g, h - w, W - g, h), "d": (g, 0, W - g, w), "g": (g, m - w / 2, W - g, m + w / 2), "f": (0, m + g, w, h - g), "b": (W - w, m + g, W, h - g), "e": (0, g, w, m - g), "c": (W - w, g, W, m - g)}
    return [box("bar", (x + bars[k][0], -0.00515, z + bars[k][1]), (x + bars[k][2], -0.0049, z + bars[k][3]), "rubber-black", bevel=0) for k in ON[c]]


def build():
    q = lambda r, i: rounded([(-0.025 + i, i), (0.025 - i, i), (0.025 - i, 0.050 - i), (-0.025 + i, 0.050 - i)], r, 5); up = Matrix.Rotation(math.radians(90), 4, "X"); parts = []
    case = slab("case", q(0.0062, 0), -0.004, 0.0040, "plastic-black-satin", edge=0.0014, steps=3); rim = slab("lcd", q(0.0034, 0.0042), 0.0036, 0.0049, "screen-lcd-gray", edge=0.0003, steps=1); back = slab("back", q(0.006, 0.004), -0.0060, -0.0035, "plastic-black-matte", edge=0.001, steps=1)
    for o in (case, rim, back): o.data.transform(up); parts.append(o)
    parts += digit("7", -0.0130, 0.0265, 0.0150, 0.0015) + digit("0", -0.0030, 0.0265, 0.0150, 0.0015) + digit("4", -0.0070, 0.0085, 0.0110) + digit("5", 0.0004, 0.0085, 0.0110); ring = [(0.0095 + 0.0014 * math.cos(a), -0.0050, 0.0395 + 0.0014 * math.sin(a)) for a in (2 * math.pi * k / 10 for k in range(10))]; parts.append(rod("degree", ring, 0.0003, "rubber-black", segments=4, closed=True))
    parts.append(box("line", (-0.0190, -0.00515, 0.0226), (0.0190, -0.0049, 0.0230), "rubber-black", bevel=0))
    for o in parts: o.data.transform(Matrix.Translation((0, 0, 0.0002)) @ Matrix.Rotation(math.radians(-9), 4, "X"))
    parts.append(box("foot", (-0.012, 0.004, 0.0), (0.012, 0.0165, 0.0030), "plastic-black-matte", bevel=0.0008)); parts.append(bar("leg", [(0, 0.0150, 0.0018), (0, 0.0105, 0.026)], 0.018, 0.0022, "plastic-black-matte", across=(1, 0, 0), r=0.0008, corner=1, ease=0.0004)); fuse("thermometer", parts); lo = min(v.co.z for v in bpy.data.objects["thermometer"].data.vertices); Y = [v.co.y for v in bpy.data.objects["thermometer"].data.vertices]; bpy.data.objects["thermometer"].data.transform(Matrix.Translation((0, -(min(Y) + max(Y)) / 2, -lo)))
