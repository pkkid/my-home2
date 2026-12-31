"""A row for the top shelf of the fridge door: a small carton of cream, lemon juice, pesto, two yogurt cups, and a jar of jam."""
from groceries import *


def build():
    G = []; a, z1, x = 0.029, 0.098, -0.148; W = "paper-carton-white"; P = [solid("carton", x - a, x + a, 0.0002, z1, -a, a, W, r=0.0010, e=0.0006)]; k = 0.0004
    P += [picture("cream", [(x - a, -a - k, 0.020), (x + a, -a - k, 0.020), (x + a, -a - k, 0.073), (x - a, -a - k, 0.073)])]; e = 0.0010; zr = z1 + 0.024; V = [(x - a, -a, z1), (x + a, -a, z1), (x + a, a, z1), (x - a, a, z1), (x - a, -e, zr), (x + a, -e, zr), (x + a, e, zr), (x - a, e, zr), (x + a - 0.018, 0, zr - 0.003), (x - a + 0.018, 0, zr - 0.003)]; me = bpy.data.meshes.new("gable"); me.from_pydata(V, [], [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 8), (1, 8, 5), (2, 6, 8), (3, 0, 9), (0, 4, 9), (3, 9, 7)]); o = add("gable", me, W); world_uv(o); P += [o, box("fin", (x - a, -0.0012, zr - 0.0004), (x + a, 0.0012, zr + 0.013), W, bevel=0.0003)]
    x = -0.080; P += [tube_bottle("lemon", [(0.0, 0.0010), (0.0200, 0.0006), (0.0245, 0.0030), (0.0250, 0.0080), (0.0250, 0.0860), (0.0225, 0.1010), (0.0150, 0.1150), (0.0115, 0.1220), (0.0110, 0.1330)], "plastic-yellow-gloss", (x, 0)), wrap("lemon", 0.0253, 0.026, 0.074, 66, at=(x, 0)), cap(0.0135, 0.1290, 0.1500, "plastic-green-tool", (x, 0))]
    P += jar("pesto", "pesto-green", 0.090, 0.0300, (-0.016, 0.0), "foil-gold", G) + cup("blueberry", at=(0.060, 0.0), h=0.072, r0=0.026, r1=0.0315) + jar("jam", "jam-raspberry", 0.098, 0.0325, (0.1385, 0.0), "plastic-red-gloss", G)
    together("food", P, "dynamic"); together("glass", G, "glass")
