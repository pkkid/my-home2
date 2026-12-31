"""Widespread faucet, polished chrome: a high arched spout and two flat levers, all on flared rounded-square feet. Origin: middle of the spout's foot on the counter."""
from bl.common import *
from bathkit import *

C = "metal-chrome-polished"
sq = lambda a, b, p=3.2, n=28: oval(a, b, n, p=p)


def foot(x, h, top, name="foot"):                            # flares out to the counter like the bell of a trumpet, with softly square corners
    S = [(0.0262, 0.0, 4.0), (0.0266, 0.0014, 4.0), (0.0262, 0.0030, 4.0), (0.0245, 0.0046, 3.8), (0.0226, 0.0085, 3.6), (0.0200, 0.0160, 3.3), (0.0178, 0.0250, 3.0), (0.0162, 0.0340, 2.8)]
    k = h / 0.034; return stack(name, [([(x + px, py) for px, py in sq(a, a * 0.96, p)], z * k) for a, z, p in S] + [([(x + px, py) for px, py in sq(top * 0.97, top * 0.97, 2.5)], h)], C, role="dynamic", angle=50)


def lever(name, side):
    """side -1: left. Hub on top of the foot, then a flat blade that sweeps outward and a little up."""
    X = side * 0.110; hub = stack("hub", [([(X + px, py) for px, py in sq(a, a, p)], z) for a, z, p in ((0.0128, 0.0405, 2.4), (0.0152, 0.0412, 2.5), (0.0154, 0.0440, 2.5), (0.0145, 0.0520, 2.5), (0.0136, 0.0590, 2.5), (0.0128, 0.0640, 2.4), (0.0112, 0.0680, 2.3), (0.0080, 0.0706, 2.2), (0.0040, 0.0716, 2))], C, role="dynamic", angle=60)
    path = [(0.000, 0.0585), (0.006, 0.0625), (0.014, 0.0668), (0.023, 0.0702), (0.033, 0.0727), (0.043, 0.0745), (0.0500, 0.0756), (0.0540, 0.0762), (0.0556, 0.0764)]; hw = [0.0075, 0.0086, 0.0088, 0.0082, 0.0080, 0.0086, 0.0088, 0.0078, 0.0050]; ht = [0.0070, 0.0064, 0.0052, 0.0042, 0.0035, 0.0031, 0.0028, 0.0024, 0.0014]
    back = 0.10                                             # the blades point slightly to the wall
    blade = sweep("blade", [(X + side * d, d * back, z) for d, z in path], [oval(a, b, 16, p=2.6) for a, b in zip(hw, ht)], C, side=(0, 1, 0), angle=60); return pivot(fuse(name, [hub, blade], "dynamic"), (X, 0, 0.041))


def build():
    feet = [foot(s * 0.110, 0.0395, 0.0118) for s in (-1, 1)]
    line = [(0.0, 0.030), (0.0, 0.050), (0.0, 0.075), (-0.0015, 0.100), (-0.0085, 0.1225), (-0.0225, 0.1385), (-0.0420, 0.1452), (-0.0620, 0.1420), (-0.0800, 0.1300), (-0.0930, 0.1130), (-0.1000, 0.0965), (-0.1020, 0.0880)]
    P = spline(line, 34, closed=False); hw = np.interp(np.linspace(0, 1, 34), [0, 0.15, 0.45, 0.8, 1], [0.0165, 0.0135, 0.0120, 0.0128, 0.0140]); ht = np.interp(np.linspace(0, 1, 34), [0, 0.15, 0.45, 0.8, 1], [0.0160, 0.0125, 0.0098, 0.0092, 0.0100])
    spout = sweep("spout", [(0, y, z) for y, z in P], [oval(a, b, 24, p=2.4) for a, b in zip(hw, ht)], C, caps=(False, False), angle=60); mouth = Vector((0, *P[-1])); t = (mouth - Vector((0, *P[-2]))).normalized()
    lip = turned("lip", [(0.0070, -0.004), (0.0070, 0.0004), (0.0085, 0.0010), (0.0096, 0.0004), (0.0099, -0.002)], C, segments=24, at=mouth, toward=t); lip.data.transform(Matrix.Translation(mouth) @ Matrix.Diagonal((1.38, 1, 1, 1)) @ Matrix.Translation(-mouth)); mesh = turned("mesh", [(0, -0.002), (0.0098, -0.002)], "rubber-black", segments=16, at=mouth, toward=t)
    fuse("body", feet + [foot(0, 0.0450, 0.0150, "collar"), spout, lip, mesh], "dynamic"); lever("lever-left", -1); lever("lever-right", 1)
