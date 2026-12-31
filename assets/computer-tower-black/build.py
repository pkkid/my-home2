"""Dark computer tower with a gray front whose small holes get denser toward the bottom."""
from kidkit import *


def build():
    W, D, H = 0.100, 0.210, 0.42; k, m = "metal-black-powder", "plastic-black-matte"; z0 = 0.016; f = -D + 0.030; parts = [box("body", (-W + 0.0015, f, z0), (W - 0.0015, D - 0.002, H - 0.003), k, 0.0020), box("side", (-W, f + 0.004, z0 + 0.003), (-W + 0.0020, D - 0.012, H - 0.006), k, 0.0008), box("side", (W - 0.0020, f + 0.004, z0 + 0.003), (W, D - 0.012, H - 0.006), k, 0.0008)]
    parts.append(prism("front", [(0, 0.0965, 0.197), (0.022, 0.0990, 0.2000), (0.026, 0.0985, 0.1995), (0.0290, 0.0955, 0.1965)], m, 0.009, 4)); parts[-1].data.transform(Matrix.Translation((0, f, H / 2 + 0.008)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    x, a, b, y = 0.090, 0.034, 0.340, -D + 0.0006; me = bpy.data.meshes.new("mesh"); me.from_pydata([(-x, y, a), (x, y, a), (x, y, b), (-x, y, b)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="UVMap")
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = (0.03 + 0.94 * c[0], 0.02 + 0.8 * c[1])
    parts.append(add("mesh", me, "steel-perforated-gray", role="shell")); parts += [box("bar", (-x, -D + 0.0002, 0.350), (x, -D + 0.004, 0.372), "plastic-graphite", 0.0014), box("line", (-x, -D + 0.0006, 0.3420), (x, -D + 0.004, 0.3436), "plastic-silver-gray", 0.0003)]
    b1 = turned("button", [(0, 0), (0.0090, 0), (0.0090, 0.0010), (0.0078, 0.0016), (0, 0.0012)], "plastic-silver-gray", 24); place(b1, (0.064, -D + 0.0006, 0.392), (0, -1, 0)); parts.append(b1)
    for q in (-0.065, -0.045): parts.append(box("socket", (q - 0.0060, -D + 0.0002, 0.3895), (q + 0.0060, -D + 0.001, 0.3945), "rubber-black", 0))
    for i in range(8): parts.append(box("vent", (-0.075, -0.09 + 0.030 * i, H - 0.0034), (0.075, -0.075 + 0.030 * i, H - 0.0026), "rubber-black", 0))
    for q, y in ((-0.07, -0.15), (0.07, -0.15), (-0.07, 0.17), (0.07, 0.17)): parts.append(prism("foot", [(0, 0.015, 0.018), (0.003, 0.017, 0.020), (z0 + 0.001, 0.017, 0.020)], "rubber-black", 0.004, center=(q, y)))
    for z in (0.05, 0.38):
        for s in (-1, 1): parts += screw((s * 0.090, D - 0.002, z), (0, 1, 0), 0.004, "metal-nickel")
    for i in range(7): parts.append(box("slot", (-0.030, D - 0.0024, 0.050 + 0.017 * i), (0.070, D - 0.0012, 0.060 + 0.017 * i), "metal-silver-satin", 0))
    parts.append(box("ports", (-0.088, D - 0.0024, 0.200), (-0.046, D - 0.0008, 0.350), "metal-silver-satin", 0)); fuse("tower", parts)
