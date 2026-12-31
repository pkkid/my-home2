"""Twelve glasses in two rows for the display cabinet: tall wine glasses behind, short stemmed bowls in front."""
from shapes import *


def stem(H, r, foot, bowl):
    """bowl: height of the bowl. Closed outline, so the wall is real glass."""
    b = H - bowl; out = [(0, 0), (foot, 0.0008), (foot, 0.0022), (foot * .4, 0.0042), (0.0045, 0.011), (0.0033, b * .5), (0.0036, b - .008)] + smooth_line([(0.0065, b), (r * .72, b + bowl * .14), (r, b + bowl * .42), (r * .96, b + bowl * .72), (r * .86, H)], 12); ins = smooth_line([(r * .86 - .0012, H), (r * .96 - .0013, b + bowl * .72), (r - .0014, b + bowl * .42), (r * .70, b + bowl * .17), (0, b + .006)], 12); return out + ins


def build():
    g = []
    for i in range(6): x = -0.315 + 0.126 * i; g.append(place(turned("glass", stem(0.205, 0.040, 0.034, 0.098), "glass-clear", 26, angle=60, role="glass"), (x, 0.065, 0))); g.append(place(turned("glass", stem(0.128, 0.041, 0.031, 0.062), "glass-clear", 26, angle=60, role="glass"), (x + 0.012, -0.062, 0)))
    o = fuse("glasses", g); o["role"] = "glass"
