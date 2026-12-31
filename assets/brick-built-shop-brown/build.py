"""A brown timber shop of toy bricks: a porch on posts, two bright windows, barrels, and a gray plank roof with a chimney. Our own design."""
from famkit import *


def build():
    b = Bricks(); b.block((-0.056, -0.040, 0), (0.056, 0.040, F), "dark-tan"); Y = 0.012; z = F
    for i in range(14): b.stud(-0.056 + (i + 0.5) * P, -0.036, F, "dark-tan", 8)
    b.block((-0.048, -0.032, F), (0.048, -0.0165, F + 0.0032), "brown")
    for i in range(11): b.block((-0.0475 + i * 0.0087, -0.0318, F + 0.0032), (-0.0475 + i * 0.0087 + 0.0080, -0.0167, F + 0.0042), "tan" if i % 4 == 1 else "dark-tan")
    def walls(x, y, z):
        if abs(x) < 0.040 and abs(y) < 0.016: return None
        front = y < -0.016
        if front and abs(x) < 0.0085 and z < 0.0288: return None
        if front and 0.0155 < abs(x) < 0.0330 and 0.0096 < z < 0.0288: return None
        if abs(x) > 0.040 and abs(y) < 0.0085 and 0.0096 < z < 0.0288: return None
        return "dark-tan" if abs(x) > 0.040 and front else ("brown", "rust", "brown", "brown")[int(z / B) % 4]
    b.sculpt((12, 6, 4), walls, origin=(0, Y, F), studs=False, seed=7); f = Y - 0.024
    b.block((-0.0078, f + 0.0020, F), (0.0078, f + 0.0045, F + 0.0286), "dark-green"); b.block((-0.0055, f + 0.0012, F + 0.015), (0.0055, f + 0.0024, F + 0.026), "light-blue"); b.round((0.0055, f + 0.0021, F + 0.0110), (0.0055, f - 0.0004, F + 0.0110), 0.0011, "gold", 8)
    for s in (-1, 1):
        x = s * 0.024; b.block((x - 0.0078, f + 0.0030, F + 0.0096), (x + 0.0078, f + 0.0046, F + 0.0288), "azure"); [b.block((x + d - 0.0006, f + 0.0012, F + 0.0096), (x + d + 0.0006, f + 0.0032, F + 0.0288), "cream") for d in (-0.0072, 0, 0.0072)]; b.block((x - 0.0078, f + 0.0012, F + 0.0186), (x + 0.0078, f + 0.0032, F + 0.0198), "cream"); b.block((x - 0.0095, f - 0.0026, F + 0.0078), (x + 0.0095, f + 0.0010, F + 0.0096), "cream")
        b.block((s * 0.0438 - 0.0008, Y - 0.0078, F + 0.0096), (s * 0.0438 + 0.0008, Y + 0.0078, F + 0.0288), "azure")
        for px in (0.0455, 0.0150): b.round((s * px, -0.0300, F + 0.0032), (s * px, -0.0300, F + 0.0330), 0.0017, "dark-tan", 8)
        b.block((s * 0.0150, -0.0308, F + 0.0118), (s * 0.0455, -0.0292, F + 0.0134), "dark-tan"); [b.block((s * (0.0195 + 0.0052 * k) - 0.0007, -0.0305, F + 0.0032), (s * (0.0195 + 0.0052 * k) + 0.0007, -0.0295, F + 0.0120), "dark-tan") for k in range(5)]
    b.wedge((-0.048, -0.0340, F + 0.0325), (0.048, f + 0.0002, F + 0.0400), "gray", "-y"); z = F + 4 * B
    for k in range(3):
        w = 0.028 - k * 0.0090
        for i in range(7): x0 = -0.056 + i * 0.016; c = ("steel", "gray", "warm-gray")[(i * 5 + k * 2) % 3]; b.wedge((x0, Y - w, z), (x0 + 0.0159, Y - w + 0.0092, z + B), c, "-y"); b.wedge((x0, Y + w - 0.0092, z), (x0 + 0.0159, Y + w, z + B), c, "+y")
        if w > 0.0095:
            for s in (-1, 1): a, c = sorted((s * 0.0478, s * 0.0400)); b.block((a, Y - w + 0.0092, z), (c, Y + w - 0.0092, z + B), "brown")
        z += B
    b.block((-0.0565, Y - 0.0035, z - 0.0010), (0.0565, Y + 0.0035, z + 0.0022), "dark-gray"); b.sculpt((2, 2, 3), lambda *a: "dark-red" if a[2] < 0.02 else "rust", origin=(0.032, Y + 0.012, z - 0.0190), seed=3); b.round((0.032, Y + 0.012, z + 0.0095), (0.032, Y + 0.012, z + 0.0140), 0.0045, "dark-gray", 10)
    for x, y, h in ((-0.040, -0.0225, 0.0120), (-0.0325, -0.0245, 0.0095)): b.round((x, y, F + 0.0042), (x, y, F + 0.0042 + h), 0.0040, "brown", 12); b.round((x, y, F + 0.0042 + h * 0.25), (x, y, F + 0.0042 + h * 0.36), 0.0043, "dark-gray", 12); b.round((x, y, F + 0.0042 + h * 0.70), (x, y, F + 0.0042 + h * 0.80), 0.0043, "dark-gray", 12)
    b.block((0.0300, -0.0270, F + 0.0042), (0.0395, -0.0190, F + 0.0110), "tan", studs=True); center([b.done()])
