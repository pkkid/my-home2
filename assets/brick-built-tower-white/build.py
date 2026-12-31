"""A slim white tower house of toy bricks: three floors with dark red bands, a round window, a balcony, and a curved roof in two steps. Our own design."""
from famkit import *


def build():
    b = Bricks(); b.block((-0.036, -0.036, 0), (0.036, 0.036, F), "gray"); Y0 = 0.004
    for i in range(9):
        for j in range(9):
            x, y = -0.036 + (i + 0.5) * P, -0.036 + (j + 0.5) * P
            if abs(x) > 0.029 or y < -0.028: b.stud(x, y, F, "gray", 8)
    for x in (-0.030, 0.030): b.sculpt((1, 1, 2), lambda *a: "green", origin=(x + (0.002 if x < 0 else -0.002), -0.0320 + 0.004 - 0.004, F), studs=True)
    def walls(w, door, top=False):
        def f(x, y, z):
            if abs(x) > w or abs(y) > w: return None
            if abs(x) < w - P and abs(y) < w - P: return None
            if y < -w + P and abs(x) < 0.0085 and not top and (z < 0.020 if door else 0.004 < z < 0.0195): return None
            if abs(x) > w - P and abs(y) < 0.0045 and 0.0096 < z < 0.0195: return None
            return "white"
        return f
    z = F
    for n, w in enumerate((0.028, 0.024, 0.020)):
        b.sculpt((int(round(2 * w / P)),) * 2 + (3,), walls(w, n == 0, n == 2), origin=(0, Y0, z), studs=False, seed=n + 2); f = Y0 - w
        if n == 0: b.block((-0.0078, f + 0.0010, z), (0.0078, f + 0.0040, z + 0.0190), "dark-red"); b.round((0.0045, f + 0.0012, z + 0.009), (0.0045, f - 0.0012, z + 0.009), 0.0011, "gold", 8)
        elif n == 1:
            b.block((-0.0078, f + 0.0030, z), (0.0078, f + 0.0044, z + 0.0190), "azure"); b.block((-0.0006, f + 0.0014, z + 0.0004), (0.0006, f + 0.0032, z + 0.0190), "dark-red"); b.block((-0.0078, f + 0.0014, z + 0.0098), (0.0078, f + 0.0032, z + 0.0109), "dark-red")
        for s in (-1, 1): b.block((s * (w - 0.0045) - 0.0008, Y0 - 0.0038, z + 0.0096), (s * (w - 0.0045) + 0.0008, Y0 + 0.0038, z + 0.0192), "azure")
        z += 3 * B; b.block((-w - 0.0040, Y0 - w - 0.0040, z), (w + 0.0040, Y0 + w + 0.0040, z + F), "dark-red"); m = int(round(2 * w / P))
        for i in range(m + 1): x = -w - 0.0040 + (i + 0.5) * P; [b.stud(x, y, z + F, "dark-red", 8) for y in (Y0 - w, Y0 + w)] if n < 2 else None
        z += F
        if n == 0:                                          # balcony rail
            for i in range(8): b.round((-0.0245 + i * 0.0070, -0.0275, z), (-0.0245 + i * 0.0070, -0.0275, z + 0.0075), 0.0009, "gold", 6)
            b.block((-0.0265, -0.0287, z + 0.0070), (0.0265, -0.0263, z + 0.0087), "dark-red")
    for k in range(3):                                      # roof: slopes on all four sides, then a small lantern
        w = 0.024 - k * 0.008; c = ("ink", "black", "ink")[k]
        b.wedge((-w, Y0 - w, z), (w, Y0 - w + 0.008, z + B * 0.8), c, "-y"); b.wedge((-w, Y0 + w - 0.008, z), (w, Y0 + w, z + B * 0.8), c, "+y")
        if w > 0.009: b.wedge((-w, Y0 - w + 0.008, z), (-w + 0.008, Y0 + w - 0.008, z + B * 0.8), c, "-x"); b.wedge((w - 0.008, Y0 - w + 0.008, z), (w, Y0 + w - 0.008, z + B * 0.8), c, "+x")
        z += B * 0.8
    b.round((0, Y0, z - 0.0005), (0, Y0, z + 0.0050), 0.0046, "gold", 12); b.round((0, Y0, z + 0.0050), (0, Y0, z + 0.0088), 0.0024, "dark-red", 10)
    b.round((0, Y0 - 0.0200 - 0.0002, F + 2 * (3 * B + F) + 0.0140), (0, Y0 - 0.0200 - 0.0016, F + 2 * (3 * B + F) + 0.0140), 0.0098, "gold", 20); b.round((0, Y0 - 0.0214, F + 2 * (3 * B + F) + 0.0140), (0, Y0 - 0.0222, F + 2 * (3 * B + F) + 0.0140), 0.0082, "light-blue", 20)
    for s in (-1, 1): b.round((s * 0.0205, -0.0290, F + 0.0175), (s * 0.0205, -0.0290, F + 0.0235), 0.0024, "yellow", 8); b.block((s * 0.0205 - 0.0010, -0.0290, F + 0.0235), (s * 0.0205 + 0.0010, Y0 - 0.0275, F + 0.0250), "black")
    center([b.done()])
