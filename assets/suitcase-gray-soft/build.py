"""Gray soft suitcase with a zipper and a dark handle, lying on its side."""
from cellarkit import *


def build():
    prof = [(0.88, 0.0), (0.96, 0.001), (0.985, 0.006), (0.997, 0.020), (1.004, 0.10), (1.005, 0.150), (1.002, 0.20), (0.994, 0.243), (0.980, 0.254), (0.95, 0.2585), (0.85, 0.260), (0.5, 0.2605)]
    b = sheet_of("body", [rounded(0.695 - 0.695 * (1 - k), 0.383 - 0.695 * (1 - k) if k > 0.7 else 0.10, 0.045, z) for k, z in prof], "fabric-cell-gray-dark", closed=True, cap=True, angle=60)
    for v in b.data.vertices: c = v.co; k = 0.0022 * noise.noise(c * 9) + 0.0012 * noise.noise(c * 24); v.co = c + Vector((c.x, c.y * 1.8, 0)).normalized() * k * (0 if c.z < 0.002 else 1) + Vector((0, 0.0075, k if c.z > 0.2 else 0))
    for z in (0.150,): sheet_of("zip", [[(x, y + 0.0075, z + v) for x, y in rounded2(0.7035, 0.3885, 0.036)] for v in (-0.004, 0.004)], "plastic-black-matte", closed=True).data["role"] = "dynamic"
    h = [Vector(p) for p in ((-0.10, -0.183, 0.085), (-0.092, -0.194, 0.085), (0.0, -0.196, 0.083), (0.092, -0.194, 0.085), (0.10, -0.183, 0.085))]; o = tube("handle", h, [0.009] * 5, "plastic-black-matte", segments=10, role="dynamic")
    for s in (-1, 1): box("tab", (s * 0.10 - 0.016, -0.1890, 0.070), (s * 0.10 + 0.016, -0.180, 0.100), "plastic-black-matte", 0.003, role="dynamic")
