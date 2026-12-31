"""Molded pool slide: one hollow channel that goes up as a ladder, over the top, and down as a flume that bends to the side."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "plastic-slide-taupe"


def build():
    path = bend([(-1.22, 0, 0.0), (-1.06, 0, 0.62), (-0.90, 0, 1.25), (-0.70, 0, 1.78), (-0.38, 0, 2.08), (0.0, 0.01, 2.06), (0.34, 0.05, 1.72), (0.66, 0.13, 1.28), (0.98, 0.25, 0.94), (1.30, 0.42, 0.78)], 4)
    n = len(path); rings = []; frames = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized(); side = V((0, 0, 1)).cross(V((d.x, d.y, 0))).normalized() if abs(d.x) > 1e-6 else V((0, 1, 0)); up = d.cross(side).normalized(); frames.append((p, d, side, up)); u = i / (n - 1)
        w = 0.33 - 0.04 * math.sin(math.pi * min(1, u * 1.3)); h = 0.20 + 0.05 * math.sin(math.pi * u) + 0.10 * max(0, 1 - u / 0.4); t = 0.028                       # half width, height of the sides
        out = [(-w - 0.030, h - 0.035), (-w - 0.036, h - 0.012), (-w - 0.018, h + 0.004), (-w + 0.008, h), (-w + 0.022, h - 0.03), (-w + 0.045, 0.07), (-w + 0.10, 0.022), (-w + 0.19, 0.004), (0, 0)]; inner = out + [(-a, b) for a, b in out[-2::-1]]
        low = [(w - 0.002, h - 0.040), (w + 0.010, 0.05), (w - 0.06, -t - 0.012), (0, -t - 0.03), (-w + 0.06, -t - 0.012), (-w - 0.010, 0.05), (-w + 0.002, h - 0.040)]
        rings.append([p + side * a + up * b for a, b in inner + low])
    P = [loft("channel", rings, M, angle=60, hard=False)]
    for k in range(6):                                                                                                                      # treads between the sides of the ladder
        z = 0.27 + k * 0.29; i = min(range(n // 2), key=lambda j: abs(path[j].z - z)); p, d, side, up = frames[i]; q = p + up * 0.085; x = V((1, 0, 0)); half = 0.27 - 0.03 * k / 6
        o = prism("tread", [(-0.030, half, 0.070, 0.015), (-0.004, half, 0.082, 0.018), (0.0, half, 0.078, 0.016)], M, corner=3); o.data.transform(Matrix.Translation((q.x + 0.01, 0, z))); P.append(o)
    i = min(range(n), key=lambda j: abs(path[j].x - 0.70)); p = path[i]; lean = 0.10                                                                            # the leg under the flume, with a foot
    P.append(loft("leg", [[(p.x - lean * (1 - u) * 0 + a * (0.17 + 0.05 * (1 - u) ** 2) * 1.0, p.y + b * (0.24 + 0.05 * (1 - u) ** 2), u * (p.z - 0.05)) for a, b in outline(1, 1, 0.45, 4)] for u in (0, 0.12, 0.3, 0.5, 0.75, 1.0)], M, angle=50, hard=False))
    P.append(prism("foot", [(0, 0.27, 0.34, 0.08), (0.022, 0.27, 0.34, 0.08), (0.034, 0.255, 0.325, 0.07)], M, center=(p.x, p.y)))
    P.append(prism("foot-2", [(0, 0.17, 0.40, 0.05), (0.022, 0.17, 0.40, 0.05), (0.034, 0.155, 0.385, 0.04)], M, center=(-1.19, 0)))
    for s in (-1, 1):                                                                                                                       # hand holes at the top, and bolts in the feet
        for j in (0.40, 0.50):
            q, d, side, up = frames[int(j * n)]; o = prism("hold", [(-0.004, 0.075, 0.016, 0.0155), (0.0035, 0.075, 0.016, 0.0155)], "plastic-black-dull", corner=4); R = Matrix((d, up, side * s if (d.cross(up)).dot(side * s) > 0 else side * s)).transposed().to_4x4(); o.data.transform(Matrix.Translation(q + up * 0.13 + side * s * (0.300)) @ R); bmesh_fix(o); P.append(o)
        for x, y in ((p.x - 0.21, p.y + s * 0.27), (p.x + 0.21, p.y + s * 0.27), (-1.19 - 0.12, s * 0.35), (-1.19 + 0.12, s * 0.35)): P.append(place(turned("bolt", [(0, 0.012), (0.012, 0.011), (0.014, 0.006), (0.022, 0.003), (0.022, 0)], "steel-galvanized", 12), (x, y, 0.034)))
    o = fuse("slide", P); apply_role(o); middle([o])


def bmesh_fix(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()


def apply_role(o): o["role"] = "dynamic"
