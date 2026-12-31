"""Black car charger on the wall with its cable in loops on a holster."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


def build():
    """Wall at y=0. z=0 is the middle of the box, the holster hangs 0.45 to its right."""
    S, M, R = "plastic-black-satin", "plastic-black-matte", "rubber-black"; p = [B.panel("case", 0.20, 0.33, [(0, 0, 0.03), (0, 0.075, 0.03), (0.004, 0.088, 0.028), (0.014, 0.096, 0.022), (0.030, 0.100, 0.015)], S), box("back", (-0.08, -0.012, -0.145), (0.08, 0, 0.145), M, 0.004)]
    p += [B.turned("gland", [(0.017, 0), (0.017, 0.03), (0.012, 0.034), (0, 0.034)], M, 16, at=(-0.04, -0.045, -0.160), toward=(0, 0, -1)), box("holder", (0.40, -0.030, -0.13), (0.48, 0, 0.05), M, 0.012), B.turned("cup", [(0.034, 0), (0.034, 0.05), (0.028, 0.055), (0, 0.055)], M, 24, at=(0.44, -0.025, -0.02), toward=(0, -1, -0.35))]
    p += [pipe([(0.44, -0.07, -0.035), (0.44, -0.115, -0.055), (0.44, -0.12, -0.18)], 0.017, S, 0.03, 14)]
    pts = [(-0.04, -0.045, -0.19), (-0.045, -0.05, -0.45), (0.02, -0.06, -0.78), (0.16, -0.07, -0.90), (0.30, -0.075, -0.80), (0.40, -0.08, -0.50), (0.43, -0.095, -0.25), (0.44, -0.12, -0.17)]; q = B.spline(pts, 40, closed=False); p.append(rod("cable", q, 0.0105, R, segments=10, role="shell"))
    q = B.spline([(0.42, -0.050, -0.10), (0.30, -0.085, -0.62), (0.40, -0.095, -0.88), (0.50, -0.090, -0.62), (0.46, -0.050, -0.10)], 36, closed=False); p.append(rod("cable", q, 0.0105, R, segments=10, role="shell")); p.append(box("led", (-0.03, -0.1012, 0.03), (0.03, -0.0995, 0.036), "plastic-white", 0, role="dynamic")); fuse("charger", p)
