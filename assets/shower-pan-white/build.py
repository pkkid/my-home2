"""White acrylic shower pan: a curb in front, a floor that falls gently to a round drain, low upstands that go behind the tile. z=0 is the bathroom floor, the front of the curb faces -y."""
from bl.common import *
from bathkit import *

M = "acrylic-white"; W, D, CURB, LIP = 1.07, 0.88, 0.147, 0.078; FRONT = -D / 2; T = 0.092; DRAIN = (0.0, 0.06)


def build():
    n = 7; y0, y1 = FRONT + T, D / 2; cy, h = (y0 + y1) / 2, y1 - y0; R = [(rrect(W, h, 0.004, n, 0, cy), 0.0), (rrect(W, h, 0.004, n, 0, cy), LIP - 0.002), (rrect(W - 0.004, h - 0.002, 0.006, n, 0, cy), LIP)]
    for i, z, r in ((0.018, LIP, 0.030), (0.0215, LIP - 0.0015, 0.034), (0.0235, LIP - 0.006, 0.036), (0.0255, 0.066, 0.040), (0.0300, 0.0585, 0.046), (0.0390, 0.0535, 0.056), (0.0560, 0.0510, 0.070)): R.append((rrect(W - 2 * i, h - 2 * i, r, n, 0, cy), z))
    R = around(R, DRAIN); R += drained(*R[-1], DRAIN, 0.052, 0.0405, 0.130)
    pan = loft("pan", [lay(p, z) for p, z in R], M, angle=50); outward(pan)
    if sum(p.normal.z * p.area for p in pan.data.polygons if 0.04 < p.center.z < 0.056) < 0: pan.data.flip_normals()
    prof = [(0.0, 0.0), (0.0, CURB - 0.014), (0.0014, CURB - 0.0075), (0.0050, CURB - 0.0028), (0.0110, CURB - 0.0006), (0.0180, CURB), (T - 0.030, CURB - 0.0010), (T - 0.020, CURB - 0.0030), (T - 0.0130, CURB - 0.0085), (T - 0.0095, CURB - 0.0180), (T - 0.0070, 0.1000), (T + 0.0030, 0.0740), (T + 0.0110, 0.0620), (T + 0.0230, 0.0550), (T + 0.0400, 0.0512), (T + 0.0600, 0.0490)]
    xs = np.linspace(-W / 2 + 0.0002, W / 2 - 0.0002, 9); curb = loft("curb", [[(x, FRONT + y, z) for x in xs] for y, z in prof], M, wrap=False, angle=50)
    if sum(p.normal.y * p.area for p in curb.data.polygons if p.center.y < FRONT + 0.001) > 0: curb.data.flip_normals()
    ends = [box("end", (s * (W / 2 - 0.0002), FRONT + 0.0195, 0), (s * (W / 2 - 0.002), FRONT + T, CURB - 0.02), M, bevel=0) for s in (-1, 1)]; floor = fuse("pan", [pan, curb] + ends); world_uv(floor)
    x, y = DRAIN; G = "metal-bronze-dark"; at = (x, y, 0.0415); rim = turned("rim", [(0.0400, 0.0010), (0.0415, 0.0022), (0.0470, 0.0026), (0.0520, 0.0014), (0.0545, -0.0004), (0.0540, -0.0020)], G, segments=48, at=at); bars = [turned("ringbar", [(r - 0.0017, 0.0006), (r - 0.0012, 0.0014), (r + 0.0012, 0.0014), (r + 0.0017, 0.0006), (r + 0.0012, -0.001), (r - 0.0012, -0.001), (r - 0.0017, 0.0006)], G, segments=36, at=at) for r in (0.0085, 0.0165, 0.0245, 0.0325)]
    spokes = [box("spoke", (-0.041, -0.0016, -0.0012), (0.041, 0.0016, 0.0011), G, bevel=0) for _ in range(4)]
    for i, o in enumerate(spokes): place(o, at, turn=45 * i)
    well = turned("well", [(0.0415, 0.0012), (0.0400, -0.004), (0.0380, -0.030), (0, -0.031)], "rubber-black", segments=36, at=at); well.data.flip_normals(); fuse("drain", [rim, well, turned("hub", [(0.004, 0.0002), (0.004, 0.0015), (0, 0.0017)], G, segments=12, at=at)] + bars + spokes, "dynamic")
