"""A long stuffed panda lying on its belly, its head at the left end (-x), looking to the front (-Y). An own design."""
from kidkit import *


from plush import *


def build():
    w, k = "plush-white", "plush-black"; b = grow("body", [((0.085, 0.0, 0.070), (0.170, 0.080, 0.070)), ((0.000, 0.0, 0.068), (0.110, 0.076, 0.066)), ((-0.080, 0.0, 0.070), (0.060, 0.066, 0.060)), ((-0.165, -0.008, 0.080), (0.086, 0.080, 0.074))], w, 7600, voxel=0.0046, soften=10, bumpy=0.0024, scale=20, flat=0.010); parts = [belt("band", b, -0.076, 0.012, (0.0, 0.068), k, 0.0022, lean=-0.006)]
    for s in (-1, 1): parts.append(ball("leg", (-0.052, s * 0.072, 0.027), (0.029, 0.046, 0.026), k, (s * 12, 0, s * 24))); parts.append(ball("leg", (0.190, s * 0.070, 0.026), (0.040, 0.034, 0.026), k, (0, 0, s * -20)))
    parts.append(patch("rump", b, (0.24, -0.028, 0.095), (0.75, -0.40, 0.55), 0.034, 0.040, k, 0.0020, dome=0.001, rings=6, sides=28)); d = Vector((-0.45, -0.89, 0.06)).normalized(); side = Vector((0.89, -0.45, 0)).normalized(); up = Vector((0, 0, 1)); c = Vector((-0.165, -0.008, 0.082)); turn = 27
    for s in (-1, 1): parts.append(ball("ear", c + side * s * 0.058 + up * 0.054 - d * 0.004, (0.024, 0.013, 0.024), k, (0, 0, turn)))
    for s in (-1, 1):
        z = (d + side * s * 0.20).normalized(); parts.append(patch("eye-patch", b, c + side * s * 0.028 + up * 0.008, z, 0.0165, 0.0215, k, 0.0018, spin=s * 0.5, dome=0.0015, rings=5, sides=24)); h, n = on(b, c + side * s * 0.026 + up * 0.012, z); parts.append(bead(h + n * 0.0026, n, 0.0062)); parts.append(bead(h + n * 0.0086 + up * 0.0020, n, 0.0013, "plastic-white"))
    h, n = on(b, c - up * 0.012, d); parts.append(ball("nose", h + d * 0.002, (0.0085, 0.0050, 0.0055), k, (0, 0, turn))); m = [on(b, c + side * a - up * z, d)[0] + d * 0.0008 for a, z in ((-0.012, 0.026), (-0.006, 0.029), (0, 0.025), (0.006, 0.029), (0.012, 0.026))]; parts.append(rod("mouth", bend(m, 4), 0.0008, k, 5)); fuse("details", parts); ground(None)
