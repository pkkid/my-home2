"""Long-slot toaster in blue gray enamel, with a black slot, a black foot, and a lever and dial on the right end."""
from appliance import *


def build():
    E, K = "enamel-blue-gray", "plastic-black-satin"; r = lambda d, z, c=0.030: (-0.190 + d, 0.190 - d, -0.085 + d, 0.085 - d, max(c - d, 0.004), z)
    s = lambda d, z: (-0.158 + d, 0.158 - d, -0.019 + d, 0.019 - d, 0.008, z)
    P = [loft("body", [r(0.003, 0.016), r(0.0006, 0.017), r(0, 0.020), r(0.0, 0.060), r(0.001, 0.120), r(0.0035, 0.172), r(0.0055, 0.184), r(0.0105, 0.1930), r(0.0180, 0.1985), r(0.0270, 0.2000), s(-0.0035, 0.2000)], E, plane="xy", k=7, caps=(True, False), hard=False, angle=40)]
    P.append(loft("slot", [s(-0.0037, 0.1996), s(-0.0034, 0.2012), s(-0.0022, 0.2020), s(-0.0008, 0.2015), s(0, 0.1990), s(0.0005, 0.060)], [K, "metal-black"], mats=[0, 0, 0, 0, 1, 1, 1], plane="xy", k=5, caps=(False, True), hard=False, angle=60))
    P.append(loft("foot", [r(0.010, 0.0035), r(0.006, 0.005), r(0.0055, 0.0165)], K, plane="xy", k=6)); P += [turn("pad", [(0.010, 0), (0.011, 0.0012), (0.010, 0.004)], "rubber-black", (x, y, 0), segments=12) for x in (-0.15, 0.15) for y in (-0.055, 0.055)]
    for y in (-0.0125, 0.0125): P += [wire("guide", rounded([(x, y, 0.075), (x, y, 0.178), (x + 0.010, y * 1.35, 0.188)], 0.006, 2), 0.0011, CHROME, n=5) for x in [-0.146 + i * 0.0225 for i in range(14)]]
    for y in (-0.0165, 0.0165): P += [wire("glow", [(-0.155, y, z), (0.155, y, z)], 0.0009, "metal-nickel", n=5) for z in (0.09, 0.115, 0.14, 0.165)]
    # right end: lever in a slit, dial, three buttons
    P += [solid("slit", -0.0030, 0.0030, 0.070, 0.160, 0.1885, 0.1898, "rubber-black", r=0.0028, e=0.0002, plane="yz")]
    pivot(together("lever", [solid("arm", -0.0022, 0.0022, 0.1445, 0.1545, 0.188, 0.1975, K, r=0.001, e=0.0005, plane="yz"), solid("lever", -0.0170, 0.0170, 0.1435, 0.1570, 0.1950, 0.2090, K, r=0.0062, e=0.0030, plane="yz", hard=False, angle=50)]), (0.1975, 0, 0.150))
    P += [turn("ring", [(0.0152, 0), (0.0152, 0.0012), (0.0140, 0.0018)], CHROME, (0.1895, 0.040, 0.050), "x", 26), turn("dial", [(0.0135, 0), (0.0132, 0.0090), (0.0120, 0.0105), (0, 0.0108)], K, (0.1895, 0.040, 0.050), "x", 26), solid("tick", 0.0393, 0.0407, 0.0540, 0.0615, 0.2000, 0.2006, "plastic-white", r=0.0004, e=0.0001, plane="yz", k=1)]
    P += [turn("button", [(0.0066, 0), (0.0066, 0.0022), (0.0056, 0.0032), (0, 0.0034)], CHROME, (0.1895, -0.040, z), "x", 18) for z in (0.034, 0.052, 0.070)]; together("toaster", P)
