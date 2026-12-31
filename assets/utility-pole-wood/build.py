"""A brown wooden utility pole with one crossarm, three insulators, and clamps for the cables below. Wires are in assets/street-wires/."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from bl.common import *
from poles import ARM, CABLES, NEUTRAL, PINS
WOOD, ZINC, CLAY = "utility-pole-brown", "metal-zinc-gray", "paint-6e6a66"


def build():
    n, H = 14, 10.55; r = lambda z: 0.165 - 0.0058 * z; v, f, uv = [], [], []; zs = [-0.9, 0, 0.6, 2.5, 5, 7.5, H - 0.012]
    for z in zs:
        for i in range(n + 1): a = 2 * math.pi * i / n; q = r(z) + (0.012 if z < 0.1 else 0); v.append((q * math.cos(a) + 0.02 * math.sin(z * 0.5), q * math.sin(a), z)); uv.append((z / 2, i / n * 0.95))
    for k in range(len(zs) - 1): f += [(k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i) for i in range(n)]
    c = len(v); v += [((r(H) - 0.014) * math.cos(2 * math.pi * i / n) + 0.02 * math.sin(H * 0.5), (r(H) - 0.014) * math.sin(2 * math.pi * i / n), H) for i in range(n)]; uv += [(0.1 * math.cos(2 * math.pi * i / n), 0.1 * math.sin(2 * math.pi * i / n)) for i in range(n)]; b = (len(zs) - 1) * (n + 1); f += [(b + i, b + i + 1, c + (i + 1) % n, c + i) for i in range(n)] + [tuple(range(c, c + n))]
    me = bpy.data.meshes.new("pole"); me.from_pydata(v, [], f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [q for p in f for i in p for q in uv[i]]); pole = add("pole", me, WOOD, role="dynamic"); smooth(pole, 50)
    x = 0.165; arm = box("arm", (x - 0.055, -1.05, ARM - 0.12), (x + 0.055, 0.80, ARM), WOOD, 0.006, role="dynamic"); world_uv(arm, along="x"); wood = [pole, arm]; metal, clay = [], []
    bar = lambda a, b, r_, m=ZINC: tube("bar", [Vector(a), (Vector(a) + Vector(b)) / 2, Vector(b)], [r_] * 3, m, 6, role="dynamic")
    for s in (-0.62, 0.62): metal.append(bar((x, s, ARM - 0.10), (0.11, 0, ARM - 0.72), 0.012))                              # braces
    def pin(y, z, px): metal.append(bar((px, y, z - 0.22), (px, y, z - 0.03), 0.011)); q = lathe("insulator", [(0, -0.11), (0.045, -0.11), (0.062, -0.095), (0.048, -0.06), (0.066, -0.045), (0.05, -0.02), (0.034, -0.012), (0.024, 0.0), (0.034, 0.012), (0.026, 0.03), (0, 0.034)], CLAY, 10, role="dynamic"); q.location = (px, y, z); apply_transform(q); clay.append(q)
    for y, z in PINS[:2]: pin(y, z, x)
    metal.append(bar((0.13, 0, 10.05), (0.13, 0, 10.52), 0.014)); pin(PINS[2][0], PINS[2][1], 0.13); metal += [box("strap", (0.02, -0.03, z), (0.145, 0.03, z + 0.05), ZINC, 0, role="dynamic") for z in (10.1, 10.4)]
    q = lathe("spool", [(0, -0.05), (0.035, -0.05), (0.038, -0.03), (0.022, 0), (0.038, 0.03), (0.035, 0.05), (0, 0.05)], CLAY, 10, role="dynamic"); q.location = (0, NEUTRAL[0], NEUTRAL[1]); apply_transform(q); clay.append(q); metal.append(box("bracket", (-0.03, NEUTRAL[0] - 0.02, NEUTRAL[1] - 0.075), (0.03, -0.10, NEUTRAL[1] - 0.05), ZINC, 0.003, role="dynamic")); metal.append(box("bracket", (-0.03, NEUTRAL[0] - 0.02, NEUTRAL[1] + 0.05), (0.03, -0.10, NEUTRAL[1] + 0.075), ZINC, 0.003, role="dynamic"))
    for y, z in CABLES: metal.append(box("clamp", (-0.05, y - 0.03, z - 0.045), (0.05, -0.10, z + 0.045), ZINC, 0.006, role="dynamic"))
    metal.append(box("ground-wire", (-0.02, 0.135, 0.0), (0.02, 0.172, 2.6), "paint-8a8782", 0.004, role="dynamic"))      # the cover over the ground wire
    for q in metal + clay: world_uv(q)
    o = join("utility-pole", wood + clay + metal); o["role"] = "dynamic"
