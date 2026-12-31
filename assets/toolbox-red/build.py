"""A small red steel toolbox, closed: folded body, gabled lid with a ridge handle, two chrome latches, rolled edges."""
from garagekit import *

D = dict(role="dynamic")

R, C, BLK = "plastic-red-gloss", "metal-chrome-polished", "plastic-black-satin"


def build():
    X, Y, Z = 0.200, 0.088, 0.118; p = []; body = []
    body.append(plate(rrect(-X, -Y, X, Y, 0.009, 4), Z - 0.006, R, 0.0030, "xy", 0.006, segments=3)); body += [plate(rrect(-X - 0.0018, -Y - 0.0018, X + 0.0018, Y + 0.0018, 0.010, 4), 0.0055, R, 0.0022, "xy", z, segments=3) for z in (0.0100, Z - 0.0060)]
    for s in (-1, 1): body.append(plate(rrect(-X + 0.030, 0.036, X - 0.030, 0.092, 0.010, 4), 0.0030, R, 0.0014, "xz", -Y - 0.0016 if s < 0 else Y - 0.0014))        # pressed field, front and back
    # lid: the gable runs along X; its skirt hangs over the body
    sk = Z - 0.0010; sec = [(-Y - 0.0034, sk - 0.0060), (-Y - 0.0034, sk + 0.0200), (-0.0560, sk + 0.0470), (-0.0240, sk + 0.0560), (0.0240, sk + 0.0560), (0.0560, sk + 0.0470), (Y + 0.0034, sk + 0.0200), (Y + 0.0034, sk - 0.0060)]; body.append(plate(soften(sec, 0.006, 3), 2 * X + 0.0070, R, 0.0030, "yz", -X - 0.0035, segments=3, angle=35)); body.append(plate(rrect(-X + 0.040, -0.0170, X - 0.040, 0.0170, 0.012, 4), 0.0032, R, 0.0014, "xy", sk + 0.0545)); fuse("box", body, "shell")
    # hinge rod behind, latches in front
    p.append(rod((-X + 0.012, Y + 0.0052, Z + 0.0060), (X - 0.012, Y + 0.0052, Z + 0.0060), 0.0026, "steel-galvanized", 10, **D)); y = -Y - 0.0036
    for x in (-0.118, 0.118):
        p += [plate(rrect(x - 0.0145, Z - 0.0420, x + 0.0145, Z - 0.0120, 0.003, 3), 0.0022, C, 0.0007, "xz", y - 0.0002, **D), plate(rrect(x - 0.0130, Z + 0.0020, x + 0.0130, Z + 0.0175, 0.003, 3), 0.0022, C, 0.0007, "xz", y - 0.0012, **D)]
        p.append(plate(soften([(y - 0.0012, Z - 0.0380), (y - 0.0075, Z - 0.0330), (y - 0.0082, Z - 0.0180), (y - 0.0058, Z + 0.0020), (y - 0.0058, Z + 0.0090), (y - 0.0024, Z + 0.0100), (y - 0.0012, Z + 0.0040), (y - 0.0030, Z - 0.0060), (y - 0.0050, Z - 0.0190), (y - 0.0046, Z - 0.0310)], 0.0018, 3), 0.0180, C, 0.0006, "yz", x - 0.0090, angle=50, **D))
        p += [turned([(0.0024, 0), (0.0022, 0.0010), (0, 0.0014)], (x + u, y - 0.0002, Z - 0.0390), (0, -1, 0), C, 10, **D) for u in (-0.0112, 0.0112)]
    # handle: steel ends, black grip, lying on the ridge
    top = sk + 0.0570
    for s in (-1, 1): p += [box("post", (s * 0.066 - 0.007, -0.0110, top - 0.0008), (s * 0.066 + 0.007, 0.0110, top + 0.0060), C, bevel=0.0022, **D)]
    p.append(pipe([(-0.066, 0, top + 0.004), (-0.060, 0, top + 0.0270), (0.060, 0, top + 0.0270), (0.066, 0, top + 0.004)], 0.0036, C, bend=0.012, segments=10, **D)); p.append(pipe([(-0.046, 0, top + 0.0270), (-0.040, 0, top + 0.0270), (0, 0, top + 0.0270), (0.040, 0, top + 0.0270), (0.046, 0, top + 0.0270)], [0.0070, 0.0088, 0.0098, 0.0088, 0.0070], BLK, segments=18, squash=(1.0, 0.85), **D))
    p += [box("foot", (sx * 0.176 - 0.014, sy * 0.066 - 0.012, 0), (sx * 0.176 + 0.014, sy * 0.066 + 0.012, 0.0075), "rubber-black", bevel=0.002, **D) for sx in (-1, 1) for sy in (-1, 1)]; fuse("fittings", p, "dynamic")
