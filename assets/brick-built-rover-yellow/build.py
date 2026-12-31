"""A six-wheeled yellow rover with a camera mast and a sun panel, of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks()
    b.sculpt((13, 6, 2), lambda x, y, z: "dark-gray" if z < B else "yellow", origin=(0, 0, 0.018), seg=8)
    b.sculpt((6, 6, 2), lambda x, y, z: "yellow" if not (x > 0.012 and z > B) else None, origin=(-0.004, 0, 0.018 + 2 * B), seg=8)
    b.wedge((0.020, -0.024, 0.018 + 2 * B), (0.036, 0.024, 0.018 + 3 * B), "yellow", "+x"); b.wedge((0.012, -0.024, 0.018 + 3 * B), (0.0200, 0.024, 0.018 + 4 * B), "light-blue", "+x")
    for x in (-0.042, 0.0, 0.042):
        for s in (-1, 1):
            b.round((x, s * 0.022, 0.0175), (x, s * 0.030, 0.0175), 0.0040, "gray", 10); b.round((x, s * 0.029, 0.0175), (x, s * 0.0435, 0.0175), 0.0165, "black", 24); b.round((x, s * 0.0430, 0.0175), (x, s * 0.0445, 0.0175), 0.0090, "white", 18); b.round((x, s * 0.0442, 0.0175), (x, s * 0.0455, 0.0175), 0.0032, "dark-gray", 10)
            for k in range(12):
                q = 2 * math.pi * k / 12; keep = b.M; b.M = Matrix.Translation((x, s * 0.03625, 0.0175)) @ Matrix.Rotation(q, 4, "Y"); b.block((-0.0014, -0.0068, 0.0160), (0.0014, 0.0068, 0.0176), "black"); b.M = keep
        b.block((x - 0.012, -0.0465, 0.0368), (x + 0.012, -0.0245, 0.0394), "yellow"); b.block((x - 0.012, 0.0245, 0.0368), (x + 0.012, 0.0465, 0.0394), "yellow")
    b.round((0.044, 0.012, 0.037), (0.044, 0.012, 0.086), 0.0024, "gray", 10); b.block((0.0375, 0.003, 0.086), (0.0505, 0.021, 0.0956), "white")
    for y in (0.0075, 0.0165): b.round((0.0500, y, 0.0908), (0.0535, y, 0.0908), 0.0032, "black", 12)
    b.round((-0.044, 0, 0.037), (-0.044, 0, 0.062), 0.0024, "gray", 10); b.M = Matrix.Translation((-0.044, 0, 0.066)) @ Matrix.Rotation(math.radians(-22), 4, "Y"); b.block((-0.026, -0.034, 0), (0.026, 0.034, F), "gray")
    for i in range(4):
        for j in range(5): b.block((-0.0245 + i * 0.01235, -0.0325 + j * 0.0131, F), (-0.0245 + i * 0.01235 + 0.0112, -0.0325 + j * 0.0131 + 0.0119, F + 0.0009), "navy", bottom=False)
    b.M = Matrix()
    for s in (-1, 1): b.round((0.0515, s * 0.016, 0.0320), (0.0545, s * 0.016, 0.0320), 0.0034, "cream", 12)
    b.round((-0.018, -0.012, 0.018 + 4 * B), (-0.018, -0.012, 0.018 + 4 * B + 0.005), 0.0036, "orange", 12)
    center([b.done()])
