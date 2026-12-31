"""Garden shed of molded tan resin, closed: grooved walls, dark double doors in the front under a gable, a window on each side of them, and a gray green roof."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M, R = "plastic-shed-tan", "plastic-shed-roof"


def build():
    W, D, E, T = 3.0, 2.4, 1.92, 2.42; P = [box("floor", (-W / 2 - 0.01, -D / 2 - 0.01, 0), (W / 2 + 0.01, D / 2 + 0.01, 0.07), M, 0.01)]
    for a, w, off in ((0, W, D / 2), (math.pi / 2, D, W / 2), (math.pi, W, D / 2), (-math.pi / 2, D, W / 2)): o = grooved("wall", w - 0.02, E - 0.06, 0.05, M, 0.15, 0.007, 0.012); o.data.transform(Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0, -off + 0.05, 0.06))); P.append(o)
    for x in (-1, 1):
        for y in (-1, 1): P.append(box("corner", (x * W / 2 - 0.05 - x * 0.035, y * D / 2 - 0.05 - y * 0.035, 0.05), (x * W / 2 + 0.05 - x * 0.035, y * D / 2 + 0.05 - y * 0.035, E), M, 0.01))
    for x in (-W / 2 + 0.02, W / 2 - 0.05): P.append(extrude("gable", [(-D / 2 + 0.01, E - 0.02), (D / 2 - 0.01, E - 0.02), (0, T - 0.03)], 0.03, M, axis="x", at=x))
    def slope(a, b, x0, x1, name="roof"):                                                                        # a roof half as broad overlapping panels
        a, b = V((0, *a)), V((0, *b)); n = max(1, round((x1 - x0) / 0.5)); d = (b - a).normalized(); up = V((1, 0, 0)).cross(d); up = up if up.z > 0 else -up
        for k in range(n): u, v = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n; ring = lambda x, h: [V((x, *(a + up * 0)[1:])), V((x, *b[1:])), V((x, *(b + up * h)[1:])), V((x, *(a + up * h)[1:]))]; P.append(loft(name, [ring(u, 0.035), ring(u + 0.02, 0.050), ring(u + 0.05, 0.050), ring(u + 0.07, 0.035), ring(v, 0.035)], R))
    for s in (-1, 1): slope((s * (D / 2 + 0.14), E - 0.05), (0, T), -W / 2 - 0.10, W / 2 + 0.10)
    P.append(extrude("ridge", [(-0.10, T - 0.010), (0, T + 0.055), (0.10, T - 0.010), (0, T + 0.03)], W + 0.24, R, axis="x", at=-W / 2 - 0.12)); y = -D / 2
    P.append(extrude("door-gable", [(-0.86, 0.06), (0.86, 0.06), (0.86, 1.94), (0, 2.27), (-0.86, 1.94)], 0.08, M, axis="y", at=y - 0.06, bevel=0.006))
    for s in (-1, 1):                                                                                             # the small roof over the doors
        a, b = V((s * 0.99, 0, 1.92)), V((0, 0, 2.30)); up = V((-(b - a).z, 0, (b - a).x)).normalized(); up = up if up.z > 0 else -up; P.append(loft("porch-roof", [[V((p.x, q, p.z)) for p in (a, b, b + up * 0.04, a + up * 0.04)] for q in (y - 0.17, y + 0.85)], R))
        o = grooved("door", 0.74, 1.74, 0.035, "plastic-brown-dark", 0.123, 0.006, 0.010); o.data.transform(Matrix.Translation((s * 0.374, y - 0.055, 0.11))); P.append(o); P.append(box("pull", (s * 0.07 - 0.012, y - 0.122, 0.92), (s * 0.07 + 0.012, y - 0.088, 1.12), "plastic-black-matte", 0.005))
        for z in (0.35, 0.95, 1.55): P.append(box("hinge", (s * 0.745 - 0.02, y - 0.097, z), (s * 0.745 + 0.02, y - 0.06, z + 0.09), "plastic-brown-dark", 0.004))
        x = s * 1.18; P.append(box("pane", (x - 0.15, y - 0.012, 1.08), (x + 0.15, y - 0.003, 1.56), "glass-car-dark", 0)); P += [box("frame", lo, hi, "plastic-white", 0.004) for lo, hi in (((x - 0.19, y - 0.03, 1.04), (x - 0.15, y + 0.01, 1.60)), ((x + 0.15, y - 0.03, 1.04), (x + 0.19, y + 0.01, 1.60)), ((x - 0.15, y - 0.03, 1.04), (x + 0.15, y + 0.01, 1.08)), ((x - 0.15, y - 0.03, 1.56), (x + 0.15, y + 0.01, 1.60)), ((x - 0.15, y - 0.022, 1.31), (x + 0.15, y + 0.005, 1.33)))]
    o = fuse("shed", P); o["role"] = "dynamic"; middle([o])
