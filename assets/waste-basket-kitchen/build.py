"""Kitchen waste basket for under the sink: a gray tub with rounded corners that widens to the top, and a white bag folded over its rim. Origin in the middle of the floor."""
from bl.common import *
from bathkit import *

W, D, H = 0.236, 0.330, 0.400


def build():
    Q = 128; ring = lambda k, i=0.0: [(x, y) for x, y, _ in spline([(x, y, 0) for x, y in rrect(W - 0.050 + 0.040 * k - 2 * i, D - 0.060 + 0.050 * k - 2 * i, 0.042, 8)], Q)]
    rise = lambda i, z: [(x, y, z) for x, y in ring(z / H, i)]
    def skin(name, rows, mat, close=(False, False)):
        V = [p for r in rows for p in r]; F = [(i * Q + j, i * Q + (j + 1) % Q, (i + 1) * Q + (j + 1) % Q, (i + 1) * Q + j) for i in range(len(rows) - 1) for j in range(Q)]
        if close[0]: F.append(tuple(range(Q))[::-1])
        if close[1]: F.append(tuple((len(rows) - 1) * Q + j for j in range(Q)))
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = add(name, me, mat, role="dynamic"); smooth(o, 50); world_uv(o); return o
    tub = skin("tub", [rise(0.004, 0.0), rise(0.001, 0.003), rise(0.0, 0.010), rise(0.0, 0.20), rise(0.0, 0.392)], "plastic-shade-gray", (True, False))
    # the bag hangs loosely inside, runs over the rim, and ends in a wavy hem outside
    fold = lambda i, z, much, seed: [(x * (1 + much * w / 0.12), y * (1 + much * w / 0.16), z + much * 2.2 * v) for j, (x, y) in enumerate(ring(z / H, i)) for w, v in [(math.sin(j * math.tau * 9 / Q + seed) * 0.6 + math.sin(j * math.tau * 23 / Q + seed * 2) * 0.4, math.sin(j * math.tau * 5 / Q + seed))]]
    bag = skin("bag", [fold(-0.0035, 0.338, 0.0011, 1), fold(-0.0032, 0.352, 0.0009, 1.1), fold(-0.0026, 0.375, 0.0005, 1.3), fold(-0.0026, 0.392, 0.0003, 1.4), rise(-0.0010, H - 0.0010), rise(0.0020, H), rise(0.0045, H - 0.0030), fold(0.0065, 0.380, 0.0010, 2), fold(0.0110, 0.330, 0.0022, 2.6), fold(0.0150, 0.240, 0.0030, 3.4), fold(0.0190, 0.130, 0.0034, 4.1), fold(0.0300, 0.050, 0.0026, 5), fold(0.0550, 0.030, 0.0016, 6)], "plastic-liner-white", (False, True))
    fuse("basket", [tub, bag], "dynamic")
