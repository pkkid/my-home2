"""A black 27 inch monitor on a flat foot, screen off."""
from famkit import *


def build():
    M, G = "plastic-black-satin", "plastic-black-matte"; W, H, zb = 0.610, 0.360, 0.140; y = -0.030
    def ring(w, h, r, yy, dz=0.0): return [(a, yy, zb + H / 2 + dz + b) for a, b in rect(w, h, r, 3)]
    body = loft("body", [ring(W - 0.0016, H - 0.0016, 0.004, y), ring(W, H, 0.005, y + 0.001), ring(W, H, 0.005, y + 0.012), ring(W - 0.004, H - 0.004, 0.006, y + 0.015), ring(W - 0.10, H - 0.07, 0.030, y + 0.026, 0.0), ring(W - 0.20, H - 0.13, 0.030, y + 0.046, 0.0), ring(W - 0.215, H - 0.145, 0.028, y + 0.048, 0.0)], M, angle=30); world_uv(body)
    b, bb = 0.0070, 0.0165; x0, x1, z0, z1 = -W / 2 + b, W / 2 - b, zb + bb, zb + H - b; parts = [body]
    for lo, hi in (((-W / 2 + 0.001, y - 0.0016, zb + 0.001), (W / 2 - 0.001, y + 0.001, z0)), ((-W / 2 + 0.001, y - 0.0016, z1), (W / 2 - 0.001, y + 0.001, zb + H - 0.001)), ((-W / 2 + 0.001, y - 0.0016, z0), (x0, y + 0.001, z1)), ((x1, y - 0.0016, z0), (W / 2 - 0.001, y + 0.001, z1))): parts.append(box("bezel", lo, hi, G, bevel=0.0004))
    parts.append(box("button", (W / 2 - 0.040, y - 0.0021, zb + 0.0055), (W / 2 - 0.026, y - 0.0010, zb + 0.0085), "plastic-graphite", bevel=0.0004, role="dynamic"))
    for k in range(22): parts.append(box("slot", (-0.147 + k * 0.014, y + 0.0474, zb + H / 2 + 0.076), (-0.141 + k * 0.014, y + 0.0484, zb + H / 2 + 0.092), "rubber-black", bevel=0))
    parts.append(box("mount", (-0.060, y + 0.046, zb + H / 2 - 0.062), (0.060, y + 0.058, zb + H / 2 + 0.062), G, bevel=0.004))
    parts.append(bar("neck", [(0, 0.047, 0.012), (0, 0.045, 0.12), (0, 0.041, 0.25), (0, 0.037, 0.372)], [0.100, 0.082, 0.074, 0.074], [0.030, 0.026, 0.024, 0.024], M, across=(1, 0, 0), r=0.008, corner=3)); parts.append(rod("hole", [(0, 0.0275, 0.100), (0, 0.0625, 0.098)], 0.0170, "plastic-graphite", segments=20))
    pts = [(0.118 * math.copysign(abs(math.cos(q)) ** 0.55, math.cos(q)), 0.010 + 0.089 * math.copysign(abs(math.sin(q)) ** 0.55, math.sin(q))) for q in (2 * math.pi * (k + 0.5) / 36 for k in range(36))]; parts.append(slab("foot", pts, 0, 0.013, M, edge=0.003, steps=2))
    fuse("monitor", parts); me = bpy.data.meshes.new("screen"); me.from_pydata([(x0, y - 0.0004, z0), (x1, y - 0.0004, z0), (x1, y - 0.0004, z1), (x0, y - 0.0004, z1)], [], [(0, 1, 2, 3)]); s = add("screen", me, "screen-black-gloss", role="shell"); uv = me.uv_layers.new(name="UVMap")
    for l, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = (c[0] * (x1 - x0) / 0.9, c[1] * (z1 - z0) / 0.9)
