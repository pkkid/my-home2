"""A 28 inch TV on a swing arm. Origin: under the middle of the panel. The wall it hangs on runs past at an angle: it stands 27 degrees off the back of the screen."""
from kidkit import *


def build():
    W, H, y = 0.320, 0.39, -0.030; M, G = "plastic-black-gloss", "plastic-black-matte"; ring = lambda w, h, r, yy: [(a, yy, H / 2 + b) for a, b in rect(w, h, r, 3)]; parts = []
    o = loft("body", [ring(0.6386, H - 0.0014, 0.005, y), ring(0.64, H, 0.006, y + 0.0012), ring(0.64, H, 0.006, y + 0.016), ring(0.632, H - 0.008, 0.007, y + 0.0205), ring(0.52, H - 0.09, 0.03, y + 0.027), ring(0.42, H - 0.15, 0.03, y + 0.046), ring(0.405, H - 0.165, 0.028, y + 0.048)], G, angle=30); world_uv(o); parts.append(o)
    b, bb = 0.0135, 0.0290; x0, x1, z0, z1 = -W + b, W - b, bb, H - b
    for lo, hi in (((-W + 0.001, y - 0.0022, 0.001), (W - 0.001, y + 0.001, z0)), ((-W + 0.001, y - 0.0022, z1), (W - 0.001, y + 0.001, H - 0.001)), ((-W + 0.001, y - 0.0022, z0), (x0, y + 0.001, z1)), ((x1, y - 0.0022, z0), (W - 0.001, y + 0.001, z1))): parts.append(box("bezel", lo, hi, M, 0.0007))
    parts.append(box("eye", (W - 0.052, y - 0.0026, 0.0100), (W - 0.040, y - 0.0018, 0.0150), "plastic-smoke-dark", 0.0003))
    for i in range(16): parts.append(box("slot", (-0.125 + 0.016 * i, y + 0.0475, H / 2 + 0.060), (-0.117 + 0.016 * i, y + 0.0484, H / 2 + 0.085), "rubber-black", 0))
    k = "metal-black-powder"; n = Vector((-0.454, -0.891, 0)); side = Vector((-n.y, n.x, 0)); P = Vector((-0.037, 0.2040, H / 2)); q = Vector((0, 0.0, H / 2)); rot = lambda v: Matrix((side, -n, Vector((0, 0, 1)))).transposed().to_4x4()
    pl = box("wallplate", (-0.030, -0.006, -0.085), (0.030, 0.0, 0.085), k, 0.0015); pl.data.transform(Matrix.Translation(P) @ rot(0)); parts.append(pl); fork = box("fork", (-0.016, -0.046, -0.030), (0.016, -0.005, 0.030), k, 0.003); fork.data.transform(Matrix.Translation(P) @ rot(0)); parts.append(fork)
    a = P + n * 0.050; c = q + Vector((0, 0.060, 0)); parts.append(bar("arm", [a, a.lerp(c, 0.5), c], 0.036, 0.016, k, across=(0, 0, 1), r=0.004, corner=2, ease=0))
    for p in (a, c): parts.append(rod("knuckle", [p - Vector((0, 0, 0.033)), p + Vector((0, 0, 0.033))], 0.0125, k, 16)); parts.append(rod("bolt", [p + Vector((0, 0, 0.0325)), p + Vector((0, 0, 0.0375))], 0.0065, "metal-nickel", 6))
    parts.append(box("vesa", (-0.055, 0.0175, H / 2 - 0.055), (0.055, 0.0215, H / 2 + 0.055), k, 0.001)); parts.append(box("neck", (-0.014, 0.0200, H / 2 - 0.022), (0.014, 0.050, H / 2 + 0.022), k, 0.002)); parts[-2].data.transform(Matrix.Translation((0, 0.0010, 0)))
    for x in (-0.0375, 0.0375):
        for z in (-0.0375, 0.0375): parts += screw((x, 0.0222, H / 2 + z), (0, 1, 0), 0.0045, "metal-nickel")
    for z in (-0.068, 0.068): v = P + n * 0.0060; parts += screw((v.x, v.y, H / 2 + z), tuple(n), 0.0060, "metal-nickel")
    fuse("tv", parts); me = bpy.data.meshes.new("screen"); me.from_pydata([(x0, y - 0.0006, z0), (x1, y - 0.0006, z0), (x1, y - 0.0006, z1), (x0, y - 0.0006, z1)], [], [(0, 1, 2, 3)]); s = add("screen", me, "screen-black-plain", role="shell"); uv = me.uv_layers.new(name="UVMap")
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = c
