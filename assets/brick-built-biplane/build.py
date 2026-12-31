"""A little teal and cream biplane of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks()
    b.sculpt((12, 2, 6), lambda x, y, z: "teal" if z > (0.0064 if x < 0 else 0) + max(0, -x - 0.02) * 0.10 and z < 0.0192 - max(0, -x - 0.016) * 0.12 else None, h=F, origin=(-0.002, 0, 0.016), seg=8)
    b.round((0.046, 0, 0.0255), (0.0555, 0, 0.0255), 0.0092, "dark-gray", 20); b.round((0.0555, 0, 0.0255), (0.0620, 0, 0.0255), 0.0036, "gold", 12)
    b.M = Matrix.Translation((0.0590, 0, 0.0255)) @ Matrix.Rotation(math.radians(28), 4, "X"); b.block((-0.0010, -0.0032, -0.022), (0.0010, 0.0032, 0.022), "brown"); b.M = Matrix()
    for z, x, c in ((0.0195, 0.014, "cream"), (0.0480, 0.018, "cream")):
        for s in (-1, 1): b.block((x - 0.012, min(0, s * 0.040), z), (x + 0.012, max(0, s * 0.040), z + F), c, studs=z > 0.03); b.block((x - 0.012, min(s * 0.040, s * 0.056), z), (x + 0.012, max(s * 0.040, s * 0.056), z + F), "coral", studs=z > 0.03)
    for s in (-1, 1):
        for dx in (-0.007, 0.008): b.round((0.014 + dx, s * 0.036, 0.0225), (0.018 + dx, s * 0.036, 0.0482), 0.0014, "brown", 6); b.round((0.016 + dx, s * 0.006, 0.0345), (0.018 + dx, s * 0.009, 0.0482), 0.0012, "brown", 6)
        b.round((0.024, s * 0.010, 0.0170), (0.026, s * 0.017, 0.0085), 0.0014, "dark-gray", 6); b.round((0.026, s * 0.0155, 0.0082), (0.026, s * 0.0205, 0.0082), 0.0082, "black", 18); b.round((0.026, s * 0.0203, 0.0082), (0.026, s * 0.0215, 0.0082), 0.0042, "cream", 12)
    b.block((-0.050, -0.022, 0.0275), (-0.036, 0.022, 0.0300), "cream"); b.wedge((-0.052, -0.0016, 0.0300), (-0.036, 0.0016, 0.0460), "coral", "+x"); b.round((-0.044, 0, 0.0235), (-0.048, 0, 0.0000), 0.0014, "dark-gray", 6)
    b.round((-0.006, 0, 0.0340), (-0.006, 0, 0.0400), 0.0052, "brown", 12); b.round((-0.006, 0, 0.0400), (-0.006, 0, 0.0470), 0.0042, "tan", 12)
    b.wedge((0.001, -0.006, 0.0352), (0.007, 0.006, 0.0410), "light-blue", "+x")
    center([b.done()])
