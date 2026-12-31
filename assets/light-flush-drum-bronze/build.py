"""Flush ceiling light of the foyer: a bronze pan, three flat straps with brass balls, two thin bands, and a clear glass drum with two bulbs. Ceiling at z=0."""
from bl.common import *
from hallkit import *


BRONZE, R = "metal-bronze-pewter", 0.150


def band(z0, z1, r=R + 0.0012, t=0.0022):
    return turned("band", [(r, z0 + 0.0004), (r + t - 0.0004, z0), (r + t, z0 + 0.0004), (r + t, z1 - 0.0004), (r + t - 0.0004, z1), (r, z1 - 0.0004), (r, z0 + 0.0004)], BRONZE, segments=64)


def build():
    pan = turned("pan", [(0.170, 0.0), (0.1800, -0.0004), (0.1802, -0.0030), (0.1790, -0.0275), (0.1782, -0.0290), (0.1765, -0.0292), (0.1755, -0.0280), (0.1750, -0.0100)], BRONZE, segments=72); inner = turned("inner", [(0.1752, -0.0090), (0.1500, -0.0062), (0.0, -0.0060)], "paint-trim-white", segments=48); top, low = (-0.0660, -0.0540), (-0.1960, -0.1840)
    parts = [pan, inner, band(*top), band(*low)]
    for i in range(3):
        a = math.radians(20 + 120 * i); d = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-d.y, d.x, 0)); r = R + 0.0048
        parts.append(ribbon("strap", [d * 0.1765 + Vector((0, 0, -0.0120)), d * 0.1757 + Vector((0, 0, -0.0220)), d * 0.1700 + Vector((0, 0, -0.0320)), d * (r + 0.004) + Vector((0, 0, -0.0440)), d * r + Vector((0, 0, -0.0540)), d * r + Vector((0, 0, -0.1200)), d * r + Vector((0, 0, -0.2050))], 0.0125, 0.0022, BRONZE, up=t))
        for z in (sum(top) / 2, sum(low) / 2):
            b = turned("ball", [(0.0046, -0.001), (0.0046, 0.0022), (0.0030, 0.0030), (0.0030, 0.0042), (0.0058, 0.0058), (0.0078, 0.0085), (0.0084, 0.0115), (0.0076, 0.0148), (0.0050, 0.0176), (0.0, 0.0188)], "metal-brass-polished", segments=20); parts.append(place(b, d * (r + 0.0010) + Vector((0, 0, z)), d))
    bar = box("bar", (-0.055, -0.0140, -0.0330), (0.055, 0.0140, -0.0055), "paint-trim-white", 0.002); parts.append(bar)
    for i, s in enumerate((-1, 1)):
        v = Vector((s * 0.62, 0, -1)).normalized(); at = Vector((s * 0.046, 0, -0.030)) + v * 0.036; sock = turned("socket", [(0.0, -0.040), (0.0150, -0.040), (0.0162, -0.037), (0.0168, -0.004), (0.0180, -0.002), (0.0180, 0.002), (0.0150, 0.002)], "plastic-ivory-gloss", segments=24); parts.append(place(sock, at, v)); g, c = bulb(f"bulb-{i + 1}", at, v, 0.94, 24); parts.append(c)
    fuse("lamp", parts); N = 64; zt, zb = -0.0420, -0.2150
    ring = [(R * math.cos(a), R * math.sin(a)) for a in (2 * math.pi * k / N for k in range(N))]; me = bpy.data.meshes.new("glass"); me.from_pydata([(x, y, zb) for x, y in ring] + [(x, y, zt) for x, y in ring], [], [(k, (k + 1) % N, N + (k + 1) % N, N + k) for k in range(N)]); g = add("glass-drum", me, "glass-clear", role="glass"); smooth(g, 60); world_uv(g)
    q = pane("glass-bottom", [((R - 0.002) * math.cos(a), (R - 0.002) * math.sin(a), zb - 0.0015) for a in (-2 * math.pi * k / N for k in range(N))]); q["role"] = "glass"
    lip = lambda z: rod("lip", [((R - 0.0008) * math.cos(a), (R - 0.0008) * math.sin(a), z) for a in (2 * math.pi * k / N for k in range(N))], 0.0013, "glass-edge-clear", segments=6, role="shell", closed=True); fuse("glass-edges", [lip(zt), lip(zb)])
