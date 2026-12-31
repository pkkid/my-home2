"""White top-loading washer: sloped silver console, a wide lid with a smoked glass window and a curved front grip, plain bowed front. The lid folds back, and below it are a gray ring and a steel drum. Back at y=0.39."""
from bl.common import *
from bathkit import *

from machine import *


def lid(i, r):
    """Outline of the lid: straight at the hinge, a bow in front."""
    w = 0.300 - i; y1 = 0.142 - i; m = 13; P = [(x, -0.330 + i + 0.030 * (abs(x) / 0.30) ** 2) for x in np.linspace(-w + r, w - r, m)]; y = P[-1][1]; a = [(w - r + r * math.sin(t), y + r * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 7)[1:]]; q = 0.008; b = [(w - q + q * math.cos(t), y1 - q + q * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5)]; return P + a + b + [(-x, v) for x, v in b[::-1]] + [(-x, v) for x, v in a[::-1]]


def build():
    marks = [(-0.045 + dx, q, 0.024 - 0.004 * (i % 3)) for dx in (0.0, 0.110) for i, q in enumerate((0.036, 0.024, 0.012, 0.0, -0.012, -0.024, -0.036))] + [(-0.150, 0.0, 0.014), (-0.178, 0.0, 0.010), (0.155, 0.0, 0.014)]; T = TOP; HOLE = 0.212; C = (0.0, -0.100)
    parts = body(); hole(parts[0], ([(C[0] + 0.222 * math.cos(a), C[1] + 0.222 * math.sin(a), T + 0.05) for a in np.linspace(0, 2 * math.pi, 65)[:-1]], (0, 0, -1)), 0.1); fuse("body", parts + console(0.010, (0.190, 0.290), marks))
    # What the lid covers: a dark joint, a white deck of its own, because the light map is black under a closed lid, a gray ring, and the drum
    gap = loft("gap", [lay(lid(-0.0030, 0.045), T - 0.004), lay(lid(-0.0030, 0.045), T + 0.0004), lay(lid(0.0020, 0.043), T + 0.0004)], "rubber-black", role="dynamic"); up(gap); edge = lid(0.0015, 0.043); c = like(edge, HOLE + 0.012, *C); d = like(edge, HOLE, *C)
    deck = loft("deck", [lay(edge, T + 0.0003), lay(edge, T + 0.0012), lay(blend(edge, c, 0.5), T + 0.0010), lay(c, T + 0.0006), lay(like(edge, HOLE + 0.004, *C), T - 0.0012), lay(d, T - 0.0060), lay(d, T - 0.030)], E, role="dynamic", angle=50); up(deck)
    ring = turned("ring", [(HOLE + 0.004, -0.024), (HOLE - 0.010, -0.026), (HOLE - 0.018, -0.032), (HOLE - 0.020, -0.044), (HOLE - 0.014, -0.056), (HOLE + 0.006, -0.062)], "plastic-silver-gray", segments=56, at=(*C, T), angle=50); up(ring)
    drum = turned("drum", [(HOLE - 0.006, -0.055), (HOLE + 0.012, -0.075), (HOLE + 0.014, -0.110), (HOLE + 0.014, -0.200)], "steel-brushed", segments=56, at=(*C, T)); low = turned("holes", [(HOLE + 0.014, -0.200), (HOLE + 0.014, -0.440), (HOLE - 0.004, -0.468), (HOLE - 0.030, -0.480), (0.0, -0.480)], "steel-perforated-gray", segments=56, at=(*C, T))
    fins = turned("wash", [(0.0, -0.395), (0.020, -0.397), (0.032, -0.410), (0.040, -0.440), (0.080, -0.462), (0.150, -0.470), (0.158, -0.479)], "plastic-silver-gray", segments=40, at=(*C, T)); blades = [box("blade", (0.030, -0.006, 0), (0.148, 0.006, 0.020), "plastic-silver-gray", bevel=0.004) for _ in range(4)]
    for k, b in enumerate(blades): b.data.transform(Matrix.Translation((*C, T - 0.472)) @ Matrix.Rotation(math.radians(90 * k + 20), 4, "Z")); b["role"] = "dynamic"
    for o in (drum, low): inside(o)
    up(fins); fuse("tub", [gap, deck, ring, drum, low, fins, *blades], "dynamic")
    f = [(0.0, T + 0.0030, 0.044), (0.0, T + 0.0110, 0.044), (0.0016, T + 0.0150, 0.044), (0.0055, T + 0.0180, 0.043), (0.0130, T + 0.0192, 0.040), (0.0420, T + 0.0196, 0.030), (0.0450, T + 0.0190, 0.029), (0.0465, T + 0.0168, 0.028)]; fr = loft("lid", [lay(lid(i, r), z) for i, z, r in f], E, role="dynamic", angle=40); up(fr); smooth(fr, 40)
    under = loft("under", [lay(lid(i, r), z) for i, z, r in ((0.0, T + 0.0034, 0.044), (0.0015, T + 0.0022, 0.044), (0.0400, T + 0.0022, 0.030), (0.0430, T + 0.0030, 0.029), (0.0465, T + 0.0168, 0.028))], E, role="dynamic", angle=40); down(under)
    G = ((0.0460, 0.0172, 0.028), (0.0470, 0.0180, 0.028), (0.0700, 0.0188, 0.024), (0.1100, 0.0192, 0.016)); gl = loft("window", [lay(lid(i, r), T + z) for i, z, r in G], "glass-lid-smoke", last=True, role="dynamic", angle=70); up(gl); back = loft("window-back", [lay(lid(i, r), T + z - 0.0045) for i, z, r in G], "glass-lid-smoke", last=True, role="dynamic", angle=70); down(back)
    xs = np.linspace(-0.16, 0.16, 15); grip = sweep("grip", [(x, -0.3315 + 0.030 * (abs(x) / 0.30) ** 2, T + 0.0085) for x in xs], [oval(0.0045 * k, 0.0050 * k, 10) for k in np.sqrt(np.clip(1 - (np.abs(xs) / 0.1605) ** 6, 0.02, 1))], "metal-silver-satin", side=(0, 1, 0), angle=70); hinge = [box("hinge", (s * 0.262 - 0.016, 0.134, T + 0.0025), (s * 0.262 + 0.016, 0.156, T + 0.0135), E, bevel=0.003) for s in (-1, 1)]
    pivot(fuse("lid", [fr, under, gl, back, grip] + hinge, "dynamic"), (0, 0.147, T + 0.008))


def up(o): facing(o, 1)
def down(o): facing(o, -1)
def facing(o, way):
    if sum(p.normal.z * p.area for p in o.data.polygons) * way < 0: o.data.flip_normals()


def inside(o):
    """Seen from its own axis."""
    if sum(p.normal.dot(Vector((C0[0] - p.center.x, C0[1] - p.center.y, 0))) * p.area for p in o.data.polygons) < 0: o.data.flip_normals()


C0 = (0.0, -0.100)
