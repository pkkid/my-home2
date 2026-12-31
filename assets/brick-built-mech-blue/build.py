"""A blue and white walking machine with a pilot's cabin, of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks()
    for s in (-1, 1):
        o = Matrix.Translation((s * 0.026, 0, 0)); b.M = o; b.block((-0.0135, -0.030, 0), (0.0135, 0.020, 0.0075), "dark-gray"); b.wedge((-0.0120, -0.028, 0.0075), (0.0120, -0.008, 0.0170), "blue"); b.block((-0.0120, -0.008, 0.0075), (0.0120, 0.012, 0.0190), "blue")
        b.M = o @ Matrix.Translation((0, 0.002, 0.019)) @ Matrix.Rotation(math.radians(14), 4, "X"); b.block((-0.0085, -0.008, -0.003), (0.0085, 0.008, 0.034), "white"); b.block((-0.0100, -0.0115, 0.004), (0.0100, -0.0075, 0.026), "azure"); b.round((-0.0115, 0, 0.034), (0.0115, 0, 0.034), 0.0085, "dark-gray", 16)
        b.M = b.M @ Matrix.Translation((0, 0, 0.034)) @ Matrix.Rotation(math.radians(-32), 4, "X"); b.block((-0.0075, -0.0075, 0.004), (0.0075, 0.0075, 0.034), "blue"); b.block((-0.0090, -0.0105, 0.008), (0.0090, -0.0070, 0.030), "white")
    b.M = Matrix(); b.round((-0.036, 0.008, 0.084), (0.036, 0.008, 0.084), 0.0085, "dark-gray", 16)
    b.sculpt((4, 4, 1), lambda x, y, z: "gray", origin=(0, 0.004, 0.0820), studs=False)
    b.sculpt((8, 6, 5), lambda x, y, z: None if (y < -0.016 and z > 2 * B) or (abs(x) > 0.024 and z > 4 * B) else "white" if z < B or (abs(x) < 0.008 and y < 0) else "blue", origin=(0, 0.004, 0.0916), seg=8)
    b.wedge((-0.016, -0.020, 0.0916 + 2 * B), (0.016, -0.0115, 0.0916 + 4 * B), "light-blue"); b.wedge((-0.032, -0.020, 0.0916 + 2 * B), (-0.0165, -0.0115, 0.0916 + 3 * B), "blue"); b.wedge((0.0165, -0.020, 0.0916 + 2 * B), (0.032, -0.0115, 0.0916 + 3 * B), "blue")
    for x in (-0.022, 0.022): b.round((x, -0.0200, 0.0965), (x, -0.0222, 0.0965), 0.0034, "yellow", 12)
    for x, h in ((-0.018, 0.022), (-0.012, 0.014)): b.round((x, 0.018, 0.139), (x, 0.018, 0.139 + h + 0.009), 0.0010, "dark-gray", 6)
    for s in (-1, 1):
        b.M = Matrix.Translation((s * 0.032, 0.004, 0.122)); b.round((0, 0, 0), (s * 0.0060, 0, 0), 0.0080, "dark-gray", 14); b.block((min(s * 0.006, s * 0.024), -0.013, -0.011), (max(s * 0.006, s * 0.024), 0.013, 0.0130), "azure"); b.M = b.M @ Matrix.Translation((s * 0.015, 0, -0.010)) @ Matrix.Rotation(math.radians(12), 4, "X"); b.block((-0.0065, -0.007, -0.026), (0.0065, 0.007, 0), "white"); b.M = b.M @ Matrix.Translation((0, 0, -0.026)) @ Matrix.Rotation(math.radians(66), 4, "X")
        b.block((-0.0085, -0.0085, -0.008), (0.0085, 0.0085, 0.020), "blue"); b.block((-0.0060, -0.0060, 0.020), (0.0060, 0.0060, 0.028), "gray")
        for q in (-1, 1): b.block((q * 0.0055 - 0.0016, -0.0042, 0.026), (q * 0.0055 + 0.0016, 0.0042, 0.040), "dark-gray")
    b.M = Matrix(); center([b.done()])
