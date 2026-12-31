"""The plywood sheet in the corner of the basement: three plain network boxes and a small switch, white cables tied into two coils, a power adapter, and two old cards on staples. No brand, no label.
The small green lights are points in asset.json. web/src/engine/breakers.ts draws them."""
import sys
from bl.common import ROOT
sys.path[:0] = [str(ROOT / "assets/electric-panel-gray")]
from cellarkit import *
from bl.common import tube
F, BLACK, WHITE = -0.018, "plastic-black-matte", "plastic-white"


def card(name, x0, x1, z0, z1, v0, seed):
    """Card stock that has warped a little: flat at its staples, off the board at the lower corners."""
    n, m = 8, 6; w, h = x1 - x0, z1 - z0; V, Q = [], []; me = bpy.data.meshes.new(name); T = []
    for j in range(m + 1):
        for i in range(n + 1): u, v = i / n, j / m; lift = 0.0006 + 0.0065 * (1 - v) ** 2 * abs(2 * u - 1 + 0.25 * seed) ** 3 / (1 + 0.25) ** 3 + 0.0012 * math.sin(u * 3.1) * (1 - v); V.append((x0 + w * u, F - lift, z0 + h * v)); T.append((w * u / 0.42, 1 - (v0 + h * (1 - v)) / 0.32))
    for j in range(m):
        for i in range(n): a = j * (n + 1) + i; Q.append((a, a + 1, a + n + 2, a + n + 1))
    me.from_pydata(V, [], Q); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: uv.data[l.index].uv = T[l.vertex_index]
    o = add(name, me, "label-basement", role="dynamic"); smooth(o, 60); s = [box("staple", (x - 0.005, F - 0.0016, z1 - 0.009), (x + 0.005, F - 0.0006, z1 - 0.0082), "steel-galvanized", 0, role="dynamic") for x in (x0 + 0.012, x1 - 0.014)]; [world_uv(q) for q in s]; return [o, *s]


def cord(points, r=0.0022, mat=WHITE): return tube("cord", [Vector(p) for p in points], [r] * len(points), mat, segments=7, role="dynamic")


def coil(x, z, r, turns, seed, y=F - 0.012):
    """A cable wound into a ring and held by two ties."""
    P = []; n = 9 * turns
    for k in range(n + 1): a = 2 * math.pi * k / 9 + seed; q = r * (1 + 0.045 * math.sin(k * 1.7 + seed)); P.append((x + q * math.cos(a), y - 0.0035 * math.sin(k * 2.1 + seed), z + q * 1.06 * math.sin(a)))
    ties = [box("tie", (x + s * r - 0.009, y - 0.0085, z - 0.0035), (x + s * r + 0.009, y + 0.0085, z + 0.0035), BLACK, 0.0015, role="dynamic") for s in (-1, 1)]; return [cord(P), *ties], P


def build():
    b = box("board", (-0.40, F, -0.54), (0.40, 0, 0.54), "plywood-fir-old", 0.0015); world_uv(b)
    for l in b.data.uv_layers[0].data: l.uv += Vector((0.5, 0.5))          # the sheet is one picture from edge to edge
    join("cards", card("yellow", -0.365, -0.115, 0.285, 0.470, 0, 1) + card("brown", -0.345, -0.165, 0.140, 0.270, 0.188, -1))
    D = lambda n, a, c, m, bev=0.003: box(n, a, c, m, bev, role="dynamic"); P = []
    P += [D("mesh", (0.045, F - 0.030, 0.150), (0.160, F - 0.001, 0.265), WHITE, 0.012), D("hanger", (0.080, F - 0.004, 0.262), (0.125, F, 0.285), WHITE, 0.001)]
    P += [D("left", (-0.235, F - 0.042, -0.235), (-0.127, F - 0.004, -0.070), BLACK, 0.004), D("tab", (-0.200, F - 0.005, -0.075), (-0.165, F - 0.001, -0.050), BLACK, 0.001), D("right", (-0.120, F - 0.046, -0.225), (0.080, F - 0.004, -0.062), BLACK, 0.004)]
    for x0, x1 in ((-0.228, -0.134), (-0.112, 0.072)):          # rows of vents, and a glossy strip for the lights
        n = 12; P += [D("vent", (x0, F - (0.0426 if x0 < -0.2 else 0.0466), -0.215 + 0.0088 * k), (x1, F - 0.040, -0.2125 + 0.0088 * k), "backing-black", 0) for k in range(n)]
    P += [D("strip", (-0.114, F - 0.0467, -0.082), (0.074, F - 0.044, -0.070), "plastic-black-gloss", 0.0005), D("switch", (-0.020, F - 0.030, -0.400), (0.075, F - 0.003, -0.310), "plastic-blue-dark", 0.003), D("adapter", (-0.372, F - 0.040, -0.505), (-0.318, F - 0.002, -0.450), WHITE, 0.006), D("adapter", (-0.300, F - 0.034, -0.500), (-0.262, F - 0.002, -0.455), BLACK, 0.004)]
    P += [D("plug", (x - 0.006, F - 0.026, z - 0.012), (x + 0.006, F - 0.010, z + 0.004), m, 0.001) for x, z, m in ((0.090, 0.150, WHITE), (0.106, 0.150, WHITE), (-0.060, -0.226, WHITE), (-0.040, -0.226, WHITE), (0.020, -0.226, BLACK), (0.010, -0.400, WHITE), (0.030, -0.400, WHITE), (-0.180, -0.236, BLACK))]
    y = F - 0.016; A, pa = coil(0.205, -0.330, 0.058, 4, 0.4); B, pb = coil(0.200, -0.468, 0.046, 3, 2.0); P += A + B
    P += [cord([(0.090, y, 0.140), (0.098, y, 0.02), (0.135, y, -0.10), (0.215, y, -0.20), pa[0]]), cord([(0.106, y, 0.140), (0.112, y, 0.02), (0.150, y, -0.10), (0.230, y, -0.20), (0.262, y, -0.31), (0.250, y, -0.41), pb[0]])]
    P += [cord([(-0.060, y, -0.236), (-0.062, y, -0.27), (0.020, y - 0.004, -0.285), (0.110, y, -0.29), pa[-1]]), cord([(-0.040, y, -0.236), (-0.040, y, -0.262), (0.04, y, -0.268), (0.13, y, -0.255), (0.17, y, -0.27)]), cord([(0.010, y, -0.410), (0.012, y, -0.44), (0.08, y, -0.475), pb[-1]]), cord([(0.030, y, -0.410), (0.034, y, -0.425), (0.10, y, -0.42), (0.152, y, -0.375)])]
    P += [cord([(-0.180, y, -0.246), (-0.182, y, -0.33), (-0.240, y, -0.40), (-0.280, y, -0.452)], 0.0026, BLACK), cord([(0.020, y, -0.236), (0.016, y, -0.262), (-0.11, y, -0.33), (-0.22, y, -0.42), (-0.272, y, -0.452)], 0.0026, BLACK), cord([(-0.345, y, -0.445), (-0.352, y, -0.2), (-0.372, y, 0.02), (-0.380, y, 0.30), (-0.382, y, 0.535)], 0.0028)]
    for z in (0.02, -0.10): P.append(D("tie", (0.094 if z > 0 else 0.132, y - 0.004, z - 0.003), (0.118 if z > 0 else 0.154, y + 0.005, z + 0.003), BLACK, 0.001))
    join("network", P)
