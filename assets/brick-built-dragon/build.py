"""A red-brown dragon with folded-back wings and a curled tail, of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks(); body = [(-0.030, 0.004, 0.040, 0.017), (0.000, 0, 0.046, 0.022), (0.026, -0.004, 0.056, 0.019), (0.044, -0.008, 0.078, 0.0125), (0.050, -0.010, 0.100, 0.0110)]; tail = [(-0.030, 0.004, 0.038, 0.016), (-0.060, 0.012, 0.024, 0.0105), (-0.084, 0.006, 0.015, 0.0080), (-0.098, -0.014, 0.012, 0.0055)]
    def fn(*p):
        x, y, z = p
        for lx, r in ((0.026, 0.0085), (-0.026, 0.0100)):
            if near((x, abs(y), z), [(lx, 0.016, 0.040, r + 0.003), (lx - 0.004, 0.023, 0.018, r - 0.001), (lx + 0.004, 0.023, 0.002, r - 0.001)]) or (z < 0.0096 and abs(x - lx - 0.008) < 0.012 and abs(abs(y) - 0.023) < 0.009): return "tan" if z < 0.0096 and x > lx + 0.012 else "rust"
        if near(p, body): c = 0.034 + max(0, x) * 0.5; return "tan" if z < c and x < 0.02 else "tan" if x > 0.046 and z < 0.09 else "rust"
        if near(p, tail): return "rust"
        if egg(p, (0.054, -0.010, 0.111), (0.017, 0.0135, 0.0125)) or (0.056 < x < 0.090 and abs(y + 0.010) < (0.0125 if x < 0.075 else 0.0085) and 0.100 < z < (0.116 if x < 0.082 else 0.110)): return "rust"
    b.sculpt((26, 11, 14), fn, seg=8, longest=3)
    for s in (-1, 1): b.round((0.060, -0.010 + s * 0.0125, 0.1195), (0.060, -0.010 + s * 0.0168, 0.1195), 0.0042, "yellow", 14); b.round((0.0605, -0.010 + s * 0.0166, 0.1195), (0.0605, -0.010 + s * 0.0176, 0.1195), 0.0018, "black", 8); b.round((0.047, -0.010 + s * 0.007, 0.1240), (0.030, -0.010 + s * 0.013, 0.1400), 0.0030, "cream", 10)
    for x, z in ((0.030, 0.079), (0.014, 0.075), (-0.002, 0.075), (-0.018, 0.067), (-0.034, 0.061), (-0.050, 0.045)): b.wedge((x - 0.004, -0.004, z), (x + 0.004, 0.004, z + 0.0105), "orange", "-x")
    for s in (-1, 1):
        b.M = Matrix.Translation((0.012, s * 0.013, 0.066)) @ Matrix.Rotation(math.radians(s * 34), 4, "X") @ Matrix.Rotation(math.radians(-16), 4, "Y")
        b.round((0.010, 0, -0.004), (-0.004, 0, 0.074), 0.0036, "brown", 10)
        for k, (l, h, c) in enumerate(((0.016, 0.070, "orange"), (0.030, 0.064, "coral"), (0.044, 0.054, "orange"), (0.056, 0.042, "coral"))):
            for j in range(3): b.block((-l + 0.001 - 0.002 * 0, -0.0016, 0.006 + k * 0.004 + j * (h - 0.006 - k * 0.004) / 3), (-l + 0.0148, 0.0016, 0.006 + k * 0.004 + (j + 1) * (h - 0.006 - k * 0.004) / 3), c)
    b.M = Matrix(); center([b.done()])
