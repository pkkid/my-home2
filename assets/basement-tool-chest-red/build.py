"""A black tool chest in two parts: a rolling base with silver pulls and, set back on it, a flatter chest with a lid and black pulls."""
from garagekit import *
import garagekit
garagekit.BLACK = BLACK = "enamel-tool-red"


def build():
    w, d, h = 0.76, 0.46, 1.35; x = w / 2 - 0.003; yf, y1 = -0.1985, 0.228; z0, z1 = 0.128, 0.845; steel = open_box(-x, x, yf, y1, z0, z1, BLACK); a, b = -x + 0.0135, x - 0.0135; z = z1 - 0.014
    steel.append(plate(rrect(-x - 0.003, yf - 0.029, x + 0.003, 0.230, 0.006, 4), 0.006, "rubber-black", 0.002, "xy", z1 - 0.0002))                # ribbed mat on the base
    for k in range(26): u = yf - 0.020 + k * 0.0053; steel.append(box("rib", (-x + 0.006, u, z1 + 0.0050), (x - 0.006, u + 0.0026, z1 + 0.0068), "rubber-black", bevel=0))
    for tall in (0.112, 0.140, 0.190, 0.245): steel += drawer(a, b, z - tall + 0.003, z, yf + 0.002); z -= tall
    steel += lock((a + 0.090, yf - 0.0129, z1 - 0.076)); fuse("base", steel, "shell")
    X = 0.345; f, k0, k1 = -0.086, z1 + 0.0058, h - 0.098; chest = open_box(-X, X, f, y1, k0, k1, BLACK); a, b = -X + 0.0135, X - 0.0135; z = k1 - 0.004; rows = 5; tall = (k1 - k0 - 0.018) / rows
    for r in range(rows): chest += drawer(a, b, z - tall + 0.0025, z, f + 0.002, silver=False, pull=0.024); z -= tall
    lid = plate(soften([(y1, k1 + 0.0015), (y1, h), (f + 0.012, h), (f - 0.0135, h - 0.018), (f - 0.0135, k1 + 0.0015)], 0.006, 4), 2 * X + 0.004, BLACK, 0.0022, "yz", -X - 0.002, angle=30); chest.append(lid)
    chest += lock((0, f - 0.0134, k1 + 0.040))
    for s in (-1, 1):                                      # side handles in their dishes, and lid screws
        e = s * X; chest += [plate(rrect(0.020, 1.115, 0.125, 1.190, 0.010, 5), 0.0022, "metal-chrome-brushed", 0.0008, "yz", e - (0.0022 if s < 0 else 0), role="dynamic"), plate(rrect(0.029, 1.124, 0.116, 1.181, 0.007, 5), 0.0006, "metal-black-powder", 0, "yz", e + s * 0.0022 - (0.0006 if s < 0 else 0), role="dynamic"), pipe([(e + s * 0.002, 0.036, 1.176), (e + s * 0.0085, 0.036, 1.170), (e + s * 0.0085, 0.036, 1.134), (e + s * 0.0085, 0.109, 1.134), (e + s * 0.0085, 0.109, 1.170), (e + s * 0.002, 0.109, 1.176)], 0.0034, "metal-chrome-brushed", bend=0.008, segments=10, role="dynamic")]
        chest.append(screw((s * (X + 0.002), 0.20, k1 + 0.05), (s, 0, 0), 0.0055, "metal-chrome-brushed"))
    fuse("chest", chest, "shell")
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))): c = caster(sx * (x - 0.058), sy * 0.150 + 0.010, 0.050, 0.028, z0 + 0.0002, [-22, 17, 180, 180][i], brake=sy < 0); c.name = f"caster-{i + 1}"
