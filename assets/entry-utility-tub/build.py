"""Deep cream laundry tub on four steel legs, with a chrome faucet on its rear ledge."""
from shapes import *


def ring(hw, y0, y1, r, z): return [(x, y, z) for x, y in rounded([(-hw, y0), (hw, y0), (hw, y1), (-hw, y1)], r, 5)]


def build():
    C = "plastic-cream"; W, F, B, H = 0.280, -0.270, 0.270, 0.860
    R = [ring(0.225, F + 0.060, B - 0.050, 0.05, 0.505), ring(0.232, F + 0.050, B - 0.042, 0.05, 0.512), ring(0.258, F + 0.018, B - 0.012, 0.045, 0.800), ring(0.262, F + 0.014, B - 0.010, 0.045, 0.822), ring(W, F, B, 0.030, 0.826), ring(W, F, B, 0.030, H - 0.006), ring(W - 0.005, F + 0.005, B - 0.005, 0.028, H), ring(W - 0.030, F + 0.030, B - 0.100, 0.045, H), ring(W - 0.036, F + 0.036, B - 0.106, 0.045, H - 0.008), ring(0.212, F + 0.075, B - 0.120, 0.05, 0.530), ring(0.190, F + 0.095, B - 0.140, 0.05, 0.517)]
    tub = loft("tub", R, C, angle=40); world_uv(tub); d = turned("drain", [(0, 0), (0.020, 0), (0.024, 0.0025), (0.028, 0.003), (0.030, 0)], "metal-chrome-brushed", 28); place(d, (0, -0.02, 0.517)); legs = []
    for sx in (-1, 1):
        for sy, y in ((-1, F + 0.085), (1, B - 0.075)): legs += [bar("leg", [(sx * 0.232, y + sy * 0.026, 0.012), (sx * 0.212, y, 0.550)], 0.034, 0.024, "enamel-gray-outdoor", across=(1, 0, 0), r=0.003), place(turned("foot", [(0, 0), (0.018, 0), (0.018, 0.012), (0, 0.016)], "rubber-black", 16), (sx * 0.232, y + sy * 0.026, 0))]
    legs += [rod("pipe", bend([(0, -0.02, 0.510), (0, -0.02, 0.330), (0, 0.030, 0.290), (0, 0.075, 0.330), (0, 0.120, 0.370), (0, B - 0.004, 0.370)], 6), 0.021, "plastic-white", 16), turned("wall-ring", [(0, 0), (0.034, 0), (0.030, 0.008), (0, 0.010)], "metal-chrome-polished", 28)]; place(legs[-1], (0, B, 0.370), (0, -1, 0)); K = "metal-chrome-polished"; y = B - 0.050
    f = [box("deck", (-0.075, y - 0.022, H - 0.001), (0.075, y + 0.022, H + 0.016), K, 0.007), rod("spout", bend([(0, y, H + 0.010), (0, y, H + 0.125), (0, y - 0.050, H + 0.165), (0, y - 0.160, H + 0.135), (0, y - 0.170, H + 0.112)], 8), 0.0095, K, 16)]
    for s in (-1, 1): f += [place(turned("valve", [(0, 0), (0.017, 0), (0.017, 0.020), (0.012, 0.030), (0.019, 0.036), (0.019, 0.048), (0.012, 0.053), (0, 0.054)], K, 24), (s * 0.054, y, H + 0.014)), bar("lever", [(s * 0.054, y, H + 0.060), (s * 0.110, y - 0.012, H + 0.070)], 0.013, 0.006, K, across=(0, 1, 0), r=0.002)]
    for o in f + legs: o["role"] = "shell"
    fuse("tub", [tub, d]); fuse("legs", legs); fuse("faucet", f)
