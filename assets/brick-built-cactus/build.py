"""A small green cactus with a pink flower in an orange pot, of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks()
    b.sculpt((5, 5, 4), lambda x, y, z: ("rust" if z < 3 * B else "coral") if max(abs(x), abs(y)) < (0.013 if z < 2 * B else 0.021) and abs(x) + abs(y) < (0.030 if z > 2 * B else 0.018) else None, h=B * 0.7, seg=8)
    z = 4 * B * 0.7; b.round((0, 0, z - 0.001), (0, 0, z + 0.0022), 0.0125, "brown", 16)
    for k in range(5): b.round((0, 0, z + k * B), (0, 0, z + (k + 1) * B), 0.0092 if k < 4 else 0.0074, "green" if k % 2 else "dark-green", 14)
    for s, y in ((-1, 1), (1, 2)):
        zz = z + y * B + 0.005; b.round((s * 0.008, 0, zz), (s * 0.0205, 0, zz), 0.0046, "dark-green", 12)
        for k in range(2): b.round((s * 0.0205, 0, zz - 0.0046 + k * B), (s * 0.0205, 0, zz - 0.0046 + (k + 1) * B), 0.0056, "green" if k else "dark-green", 12)
    t = z + 5 * B
    for k in range(5): q = 2 * math.pi * k / 5; b.round((0.0042 * math.cos(q), 0.0042 * math.sin(q), t), (0.0050 * math.cos(q), 0.0050 * math.sin(q), t + 0.0042), 0.0030, "pink", 8)
    b.round((0, 0, t), (0, 0, t + 0.0055), 0.0024, "yellow", 8)
    center([b.done()])
