"""A rolling drawer cabinet with its own bamboo top, silver pulls, four casters, and a bar at the side to push it."""
from garagekit import *


def build():
    w, d, h = 0.70, 0.46, 0.80; x = 0.338; yf, y1 = -0.1985, 0.2235; z0, z1 = 0.126, 0.775; top = grain(plate(rrect(-w / 2, -d / 2, w / 2, d / 2, 0.006, 4), h - z1, "bamboo-butcher-block", 0.0028, "xy", z1, segments=3), "x", (0.13, 0.41))
    steel = open_box(-x, x, yf, y1, z0, z1, BLACK); z = z1 - 0.014; a, b = -x + 0.0135, x - 0.0135
    for tall in (0.112, 0.128, 0.170, 0.201): steel += drawer(a, b, z - tall + 0.003, z, yf + 0.002); z -= tall
    steel += lock((a + 0.090, yf - 0.0129, z1 - 0.075)); hx = x + 0.0002
    bar = [pipe([(hx, y, 0.700), (hx + 0.010, y, 0.700)], 0.013, BLACK, bend=0, segments=14) for y in (-0.135, 0.135)]
    steel += bar + [pipe([(hx + 0.0095, -0.150, 0.700), (hx + 0.0095, 0.150, 0.700)], 0.0024, BLACK, bend=0, segments=8)]
    fuse("top", [top], "shell"); fuse("cabinet", steel, "shell")
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))): c = caster(sx * (x - 0.055), sy * 0.150 + 0.008, 0.050, 0.026, z0 + 0.0002, [28, -14, 180, 180][i], brake=sy < 0); c.name = f"caster-{i + 1}"
