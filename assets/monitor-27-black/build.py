"""A slightly curved 27 inch monitor, black, low on its foot, screen off."""
from kidkit import *


def build():
    M, G = "plastic-black-satin", "plastic-black-matte"; W, z0, z1, R = 0.610, 0.042, 0.420, 1.50; y0 = -0.050; cols = 24; Y = lambda x, d: y0 - (R - math.sqrt(R * R - x * x)) + d; X = [(-W / 2 + W * i / cols) for i in range(cols + 1)]; parts = []
    H = lambda x: 1 - 0.0 * x; sec = lambda e, back: [(0.0012 + e, z0 + 0.0006 + e), (0.0, z0 + 0.002 + e), (0.0, z1 - 0.002 - e), (0.0012 + e, z1 - 0.0006 - e), (0.014, z1 - e), (0.018, z1 - 0.004 - e), (back, z1 - 0.055), (back, z0 + 0.050), (0.018, z0 + 0.004 + e), (0.014, z0 + e)]
    rings = []
    for i, x in enumerate(X): u = abs(x) / (W / 2); back = 0.020 + 0.034 * max(0, 1 - (u / 0.80) ** 4) ** 0.6 if u < 0.80 else 0.020; e = 0.0014 if i in (0, cols) else 0; rings.append([(x, Y(x, d), z) for d, z in sec(e, back)])
    body = loft("body", rings, M, angle=30, uv_shift=(0, 0)); world_uv(body); parts.append(body); b, bb = 0.0065, 0.0190; xs = [(-W / 2 + b + (W - 2 * b) * i / cols) for i in range(cols + 1)]
    strip = lambda za, zb, lift: sheet("bezel", [[(x, Y(x, -lift), z) for x in X] for z in (za, zb)], G, thick=0.0008)
    parts += [strip(z0 + 0.0010, z0 + bb, 0.0008), strip(z1 - b, z1 - 0.0010, 0.0008)]
    for s in (-1, 1): a = sorted((s * (W / 2 - 0.0008), s * (W / 2 - b))); parts.append(sheet("bezel", [[(x, Y(x, -0.0008), z) for x in a] for z in (z0 + bb, z1 - b)], G, thick=0.0008))
    cz = 0.250; parts.append(box("mount", (-0.055, Y(0, 0.050), cz - 0.055), (0.055, Y(0, 0.062), cz + 0.055), G, 0.004)); parts.append(bar("neck", [(0, 0.052, 0.008), (0, 0.048, 0.10), (0, 0.040, 0.20), (0, 0.034, 0.300)], [0.080, 0.062, 0.056, 0.056], [0.024, 0.022, 0.022, 0.020], M, across=(1, 0, 0), r=0.007, corner=3))
    for s in (-1, 1): parts.append(bar("foot", [(0, 0.068, 0.0075), (s * 0.060, 0.030, 0.0075), (s * 0.150, -0.048, 0.0065), (s * 0.205, -0.0940, 0.0050)], [0.050, 0.042, 0.034, 0.028], [0.015, 0.014, 0.012, 0.009], M, across=(0.6, s * 0.75, 0) if s > 0 else (0.6, -0.75, 0), r=0.004, corner=3)); parts.append(prism("pad", [(0, 0.012, 0.010), (0.0022, 0.012, 0.010)], "rubber-black", 0.004, 3, center=(s * 0.190, -0.080)))
    for i in range(18): x = -0.119 + 0.014 * i; parts.append(box("slot", (x - 0.003, Y(x, 0.0530), 0.330), (x + 0.003, Y(x, 0.0545), 0.345), "rubber-black", 0))
    parts.append(box("light", (W / 2 - 0.040, Y(W / 2 - 0.03, -0.0016), z0 + 0.007), (W / 2 - 0.028, Y(W / 2 - 0.03, 0.0), z0 + 0.010), "plastic-graphite", 0.0003)); fuse("monitor", parts)
    me = bpy.data.meshes.new("screen"); V = [(x, Y(x, -0.0004), z) for z in (z0 + bb, z1 - b) for x in xs]; n = cols + 1; me.from_pydata(V, [], [(i, i + 1, n + i + 1, n + i) for i in range(cols)]); s = add("screen", me, "screen-black-plain", role="shell"); smooth(s, 180); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: i = l.vertex_index; uv.data[l.index].uv = ((i % n) / cols, i // n)
