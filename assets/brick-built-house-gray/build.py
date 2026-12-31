"""A narrow gray town house of toy bricks with a pink ground floor, a bay window, an awning, and a stepped gable. Our own design."""
from famkit import *


def build():
    b = Bricks(); b.block((-0.040, -0.036, 0), (0.040, 0.036, F), "warm-gray"); Y = 0.008
    for i in range(10): b.stud(-0.040 + (i + 0.5) * P, -0.032, F, "warm-gray", 8)
    for s in (-1, 1): b.sculpt((1, 1, 2), lambda *a: "moss", origin=(s * 0.036, -0.016, F))
    def walls(x, y, z):
        if abs(x) < 0.024 and abs(y) < 0.016: return None
        front = y < -0.016; k = int(z / B)
        if front and -0.0165 < x < -0.0005 and k < 3: return None
        if front and 0.0075 < x < 0.0245 and k in (1, 2): return None
        if front and 0.0075 < abs(x) < 0.0245 and k in (5, 6): return None
        if abs(x) > 0.024 and abs(y) < 0.0085 and k in (1, 2, 5, 6): return None
        return "lavender" if k == 4 and front else "coral" if k < 3 else "bone" if k == 3 else "steel"
    b.sculpt((8, 6, 8), walls, origin=(0, Y, F), studs=False, seed=5); f = Y - 0.024
    b.block((-0.0158, f + 0.0020, F), (-0.0004, f + 0.0045, F + 0.0286), "teal"); b.block((-0.0130, f + 0.0012, F + 0.014), (-0.0032, f + 0.0024, F + 0.0255), "light-blue"); b.round((-0.0030, f + 0.0021, F + 0.0110), (-0.0030, f - 0.0004, F + 0.0110), 0.0011, "gold", 8)
    def window(x, z, c="white"): b.block((x - 0.0078, f + 0.0032, z), (x + 0.0078, f + 0.0046, z + 0.0192), "light-blue"); [b.block((x + d - 0.0006, f + 0.0012, z), (x + d + 0.0006, f + 0.0034, z + 0.0192), c) for d in (-0.0072, 0, 0.0072)]; b.block((x - 0.0078, f + 0.0012, z + 0.0090), (x + 0.0078, f + 0.0034, z + 0.0102), c); b.block((x - 0.0092, f - 0.0024, z - 0.0018), (x + 0.0092, f + 0.0008, z), c)
    window(0.016, F + B); [window(s * 0.016, F + 5 * B) for s in (-1, 1)]
    for s in (-1, 1): [b.block((s * 0.0278 - 0.0008, Y - 0.0078, F + k * B), (s * 0.0278 + 0.0008, Y + 0.0078, F + (k + 2) * B), "light-blue") for k in (1, 5)]
    for i in range(8): b.wedge((-0.032 + i * 0.008, f - 0.0100, F + 3 * B - 0.0015), (-0.032 + i * 0.008 + 0.0079, f + 0.0001, F + 3 * B + 0.0060), "white" if i % 2 else "coral", "-y")
    b.block((-0.0344, f - 0.0024, F + 4 * B - 0.0020), (0.0344, f + 0.0002, F + 4 * B + 0.0012), "white"); z = F + 8 * B; b.block((-0.0350, Y - 0.0275, z), (0.0350, Y + 0.0275, z + F), "white"); z += F
    for k in range(3):                                      # stepped gable at the front, slopes behind it
        w = 0.032 - k * 0.0105; b.block((-w, f, z), (w, f + 0.0078, z + 0.0078), "steel"); b.block((-w - 0.0010, f - 0.0012, z + 0.0078), (w + 0.0010, f + 0.0090, z + 0.0094), "white"); b.wedge((-w, f + 0.0080, z), (-w + 0.0107, Y + 0.024, z + 0.0094), "ink", "-x"); b.wedge((w - 0.0107, f + 0.0080, z), (w, Y + 0.024, z + 0.0094), "ink", "+x")
        if w > 0.012: b.block((-w + 0.0107, Y + 0.0160, z), (w - 0.0107, Y + 0.0238, z + 0.0094), "steel")
        z += 0.0094
    b.round((0, f - 0.0002, z - 0.0145), (0, f - 0.0014, z - 0.0145), 0.0048, "white", 16); b.round((0, f - 0.0013, z - 0.0145), (0, f - 0.0020, z - 0.0145), 0.0036, "light-blue", 16); b.block((0.0120, Y + 0.0060, z - 0.0250), (0.0200, Y + 0.0140, z + 0.0010), "rust", studs=True)
    for x, c in ((0.012, "pink"), (0.020, "yellow"), (0.028, "white")): b.round((x, -0.0215, F), (x, -0.0215, F + 0.0065), 0.0011, "green", 6); b.round((x, -0.0215, F + 0.0065), (x, -0.0215, F + 0.0092), 0.0033, c, 8)
    center([b.done()])
