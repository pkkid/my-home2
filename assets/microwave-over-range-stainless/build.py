"""Microwave over the range: steel front with one band of black glass across window and controls, a bowed handle, black sides, vents and a lamp underneath. The door opens on a lit, pale inside with a glass plate."""
from appliance import *


def build():
    W, F, B = 0.379, -0.186, 0.204; K = "metal-black-powder"
    o = lambda y, d=0: (-W + 0.003 + d, W - 0.003 - d, 0.004 + d, 0.398 - d, 0.003, y); q = lambda y, d=0, r=0.012: (-0.338 + d, 0.128 - d, 0.052 + d, 0.330 - d, r, y); E = "plastic-liner-white"
    body = [loft("body", [o(B, 0.0015), o(B - 0.0015), o(-0.1485), o(-0.150, 0.0015), q(-0.150, -0.012), q(-0.1498), q(-0.147, 0.002), q(0.155, 0.004), q(0.172, 0.018, 0.03)], [K, E], mats=[0, 0, 0, 0, 1, 1, 1, 1, 0, 1])]
    body += [turn("hub", [(0.0, 0.0085), (0.011, 0.0085), (0.013, 0.007), (0.014, 0)], "plastic-gray-shell", (-0.105, 0.012, 0.0555), segments=20)]
    for i in range(6): body.append(solid("hole", 0.02, 0.09, 0.26 + i * 0.008, 0.2635 + i * 0.008, 0.1712, 0.1700, "plastic-charcoal-shell", r=0.0015, e=0.0003, k=1))
    turn("turntable", [(0, 0.0100), (0.120, 0.0100), (0.134, 0.0115), (0.142, 0.0165), (0.1435, 0.0165), (0.136, 0.0085), (0.120, 0.0066), (0, 0.0066)], "glass-clear", (-0.105, 0.012, 0.0560), segments=48, role="glass")
    l = solid("light", 0.055, 0.105, -0.05, 0.0, 0.3262, 0.3235, "bulb-warm", r=0.008, e=0.001, plane="xy", role="light"); l["lamp"] = "inside"
    def panel(a, b, name):                                     # a steel front with a hole for the glass
        y0 = F; r = lambda d, y: (a + d, b - d, 0.0 + d, 0.400 - d, 0.003, y)
        return loft(name, [r(0, -0.1505), r(0, y0 + 0.003), r(0.0008, y0 + 0.0008), r(0.003, y0)], STEEL, caps=(False, True))
    seam = 0.158; door, front = [panel(-W, seam - 0.0008, "door")], [panel(seam + 0.0008, W, "side")]
    gz0, gz1 = 0.056, 0.326; g = lambda a, b, d, y, rs: (a + d, b - d, gz0 + d, gz1 - d, rs, y)
    for a, b, rs in ((-0.367, seam - 0.0012, (0.004, 0.0005, 0.0005, 0.004)), (seam + 0.0012, 0.336, (0.0005, 0.004, 0.004, 0.0005))): (door if a < 0 else front).append(loft("glass", [g(a, b, 0, F + 0.001, rs), g(a, b, 0, F - 0.0012, rs), g(a, b, 0.0008, F - 0.0022, rs)], GLOSS, caps=(False, True)))
    win = lambda d, y: (-0.338 + d, 0.030 - d, 0.082 + d, 0.300 - d, 0.008, y); door.append(loft("screen", [win(0, F - 0.00215), win(0.0004, F - 0.0024)], "microwave-window", caps=(False, True)))
    front.append(marks("microwave", 0.2475, F - 0.0024, 0.191, 0.092, 0.216))
    hx = 0.082; line = [(hx, F + 0.002, 0.050), (hx, F - 0.013, 0.058), (hx, F - 0.030, 0.085), (hx, F - 0.040, 0.135), (hx, F - 0.043, 0.191), (hx, F - 0.040, 0.247), (hx, F - 0.030, 0.297), (hx, F - 0.013, 0.324), (hx, F + 0.002, 0.332)]
    door += [solid("back", -W + 0.0016, seam - 0.0024, 0.0016, 0.3984, -0.1575, -0.1512, "plastic-black-satin", r=0.003, e=0.001), solid("window", -0.325, 0.115, 0.064, 0.318, -0.1514, -0.1505, GLOSS, r=0.012, e=0.0004)]
    door += [solid("latch", 0.140, 0.146, z, z + 0.018, -0.152, -0.138, "plastic-black-satin", r=0.002, e=0.0012) for z in (0.10, 0.27)]; front.append(solid("slot", 0.139, 0.147, 0.10, 0.118, -0.1504, -0.1501, "rubber-black", r=0.001, e=0.0001)); front.append(solid("slot", 0.139, 0.147, 0.27, 0.288, -0.1504, -0.1501, "rubber-black", r=0.001, e=0.0001))
    door.append(sweep("handle", path(line, 6), rr(-0.0155, 0.0155, -0.006, 0.006, 0.0045, 4), STEEL_V, up=(1, 0, 0), hard=False, angle=60)); together("front", front); pivot(together("door", door), (-W + 0.004, -0.160, 0.2))
    c = Vector((0.2475, F - 0.0027, 0.191 - 0.108 + 0.193)); display([c + Vector((-0.030, 0, -0.0125)), c + Vector((0.030, 0, -0.0125)), c + Vector((0.030, 0, 0.0125)), c + Vector((-0.030, 0, 0.0125))])
    under = []
    for s in (-1, 1):                                          # grease filters: aluminum mesh in a frame
        x0, x1 = sorted((s * 0.045, s * 0.305)); under.append(solid("filter", x0, x1, -0.055, 0.085, 0.0045, 0.0012, "metal-aluminum-satin", r=0.006, e=0.001, plane="xy"))
        for q in range(12): x = x0 + 0.016 + q * 0.0207; under.append(solid("slot", x - 0.0035, x + 0.0035, -0.044, 0.074, 0.0018, 0.0008, "rubber-black", r=0.003, e=0.0003, plane="xy", k=2))
    under.append(solid("lens", -0.30, -0.23, -0.125, -0.085, 0.0045, 0.0005, "plastic-white", r=0.008, e=0.001, plane="xy"))
    for q in range(18): x = -0.31 + q * 0.0365; body.append(solid("vent", x, x + 0.029, 0.381, 0.386, F - 0.0004, F + 0.002, "rubber-black", r=0.002, e=0.0002, k=1)) if False else None
    together("body", body + under)
