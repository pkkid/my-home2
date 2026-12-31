"""Paint can with a plain pale label and a wire handle."""
from cellarkit import *


def build():
    c = lathe("can", [(0.080, 0), (0.083, 0.001), (0.083, 0.005), (0.0805, 0.008), (0.0805, 0.022)], "steel-galvanized", 32); d = lathe("top", [(0.0805, 0.172), (0.0805, 0.180), (0.083, 0.183), (0.083, 0.189), (0.080, 0.1905), (0.076, 0.189), (0.074, 0.183), (0.066, 0.182), (0.0645, 0.186), (0, 0.186)], "steel-galvanized", 32); lathe("label", [(0.0808, 0.022), (0.0808, 0.172)], "paper-cover-cream", 32); join("can", [c, d])
    for s in (-1, 1): e = lathe("ear", [(0.010, 0), (0.010, 0.0025), (0.004, 0.0040), (0, 0.004)], "steel-galvanized", 12, role="dynamic"); e.rotation_euler = (0, math.radians(90 * s), 0); e.location = (s * 0.0806, 0, 0.158)
    tube("wire", [Vector((0.0835 * math.cos(a), -0.083 * math.sin(a), 0.158 - 0.048 * math.sin(a))) for a in np.linspace(0, math.pi, 9)], [0.0012] * 9, "steel-galvanized", segments=6, role="dynamic")
