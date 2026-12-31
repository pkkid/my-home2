"""A small sitting stuffed penguin in gray and white. An own design."""
from kidkit import *


from plush import *


def build():
    b = grow("penguin", [((0, 0, 0.064), (0.065, 0.060, 0.066)), ((0, 0, 0.040), (0.066, 0.061, 0.042)), ((0, -0.002, 0.130), (0.053, 0.050, 0.047)), ((0, 0.060, 0.026), (0.022, 0.018, 0.012), (-20, 0, 0)), ((-0.064, 0.002, 0.080), (0.012, 0.026, 0.042), (0, 24, 0)), ((0.064, 0.002, 0.080), (0.012, 0.026, 0.042), (0, -24, 0))], "plush-gray-violet", 5200, voxel=0.0036, soften=8, bumpy=0.0020, scale=28, flat=0.008); parts = [patch("belly", b, (0, -0.05, 0.062), (0, -1, 0.05), 0.045, 0.048, "plush-white", 0.0022, dome=0.003, rings=6, sides=28), patch("face", b, (-0.0195, -0.05, 0.132), (-0.12, -1, 0.05), 0.025, 0.029, "plush-white", 0.0020, rings=5, sides=24), patch("face", b, (0.0195, -0.05, 0.132), (0.12, -1, 0.05), 0.025, 0.029, "plush-white", 0.0024, rings=5, sides=24)]; h, n = on(b, (0, 0, 0.1270), (0, -1, 0)); parts.append(ball("beak", h + Vector((0, -0.004, 0)), (0.0105, 0.0115, 0.0062), "plush-orange", (8, 0, 0)))
    for s in (-1, 1): h, n = on(b, (s * 0.030, 0, 0.016), (s * 0.2, -1, 0)); parts.append(ball("foot", (h.x, h.y - 0.004, 0.0120), (0.018, 0.025, 0.0100), "plush-orange", (18, 0, s * 16))); h, n = on(b, (s * 0.0205, -0.049, 0.1400), (s * 0.3, -1, 0.1)); parts.append(bead(h + n * 0.0016, n, 0.0050))
    fuse("details", parts); ground(None)
