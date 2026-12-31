"""A green frog of bolts and chain links on a sprocket, with a wide hat and an arm stretched out. From the owner's photos."""
import importlib.util, math
from bl.common import *

spec = importlib.util.spec_from_file_location("frogkit", ROOT / "assets/figure-frog-red/frogkit.py"); k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)


def build():
    k.begin("paint-figure-green"); star = [(q * math.cos(math.pi * i / 6), q * math.sin(math.pi * i / 6)) for i, q in enumerate((0.0092, 0.0070) * 6)]
    k.gear(0.0262, 0.0058, 13, 0.0042, [star, *[(0.0145 * math.cos(math.radians(a)), 0.0145 * math.sin(math.radians(a)), 0.0018) for a in (0, 90, 180, 270)]], square=0.9)
    for s in (-1, 1):
        foot, knee, hip = (s * 0.0200, -0.004, 0.0060), (s * 0.0165, -0.008, 0.0330), (s * 0.0030, 0.000, 0.0560)
        k.lathe_to([(0, 0), (0.0046, 0), (0.0046, 0.0050), (0.0034, 0.0075), (0, 0.0075)], foot, (0, 0, 1), 10); k.wire([foot, (s * 0.0205, -0.006, 0.0200), knee, (s * 0.0100, -0.004, 0.0450), hip], 0.0026, 4); k.bolt((s * 0.0140, -0.0065, 0.0380), (s * 0.0050, -0.001, 0.0530), 0.0030, 0.0014)
    # chain links make the body
    for x, z0, z1 in ((-0.0024, 0.0560, 0.0710), (0.0024, 0.0560, 0.0710), (-0.0008, 0.0690, 0.0850), (0.0040, 0.0690, 0.0850)):
        k.keep(k.famkit.bar("p", [(x, 0, z0 - 0.002), (x, 0, (z0 + z1) / 2), (x, 0, z1 + 0.002)], [0.0092, 0.0060, 0.0092], 0.0015, k.PAINT[0], across=(0, 1, 0), r=0.0006, corner=1, ease=0.0004, role="dynamic"), 40)
        for z in (z0, z1): k.lathe_to([(0, -0.0009), (0.0050, -0.0009), (0.0050, 0.0009), (0, 0.0009)], (x, 0, z), (1, 0, 0), 14); k.lathe_to([(0, -0.0012), (0.0021, -0.0012), (0.0021, 0.0012), (0, 0.0012)], (x + (0.0012 if x > 0 else -0.0012), 0, z), (1, 0, 0), 10)
    k.rod([(-0.009, 0, 0.0860), (0.012, 0, 0.0870)], 0.0034); k.blob((-0.009, 0, 0.0860), 0.0046); k.bolt((0, 0, 0.0860), (0, -0.001, 0.1010), 0.0028); k.nut((0, 0, 0.0950), (0, 0, 1), 0.0046, 0.0035)
    # the arm and the long barrel
    k.rod([(0.0120, 0.000, 0.0870), (0.0110, -0.018, 0.0885), (0.0085, -0.030, 0.0890)], 0.0032); k.nut((0.0090, -0.028, 0.0890), (-0.1, -1, 0.02), 0.0056, 0.0046); k.blob((0.0085, -0.034, 0.0855), 0.0042, (0.7, 1.2, 1))
    for x, z in ((0.0067, 0.0905), (0.0097, 0.0905), (0.0082, 0.0878)): k.rod([(x, -0.0240 if z > 0.09 else -0.032, z), (x, -0.0720, z + 0.0010)], 0.0016)
    k.blob((0.0082, -0.0712, 0.0892), 0.0022)
    # the pistol at the hip
    k.rod([(-0.0060, -0.002, 0.0540), (-0.0150, -0.010, 0.0500), (-0.0185, -0.012, 0.0660)], 0.0017, 0.002); k.blob((-0.0185, -0.012, 0.0665), 0.0030); k.rod([(-0.0185, -0.012, 0.0660), (-0.0290, -0.018, 0.0470)], 0.0021); k.blob((-0.0165, -0.011, 0.0555), 0.0026); k.rod([(-0.0110, -0.007, 0.0580), (-0.0200, -0.013, 0.0560)], 0.0016)
    # the head
    k.dome((0, -0.003, 0.1060), (0, 0.18, -1), 0.0118, 0.0062); k.lathe_to([(0, 0), (0.0116, 0), (0.0120, 0.0007), (0.0114, 0.0014), (0, 0.0012)], (0, -0.003, 0.1062), (0, -0.18, 1), 20); k.dome((0, -0.002, 0.1110), (0, -0.10, 1), 0.0122, 0.0118); k.blob((0, 0.004, 0.1090), 0.0060)
    for s in (-1, 1): k.bolt((s * 0.0056, 0.002, 0.1225), (s * 0.0060, -0.0105, 0.1225), 0.0024); k.head((s * 0.0060, -0.0110, 0.1225), (0, -1, 0), 0.0046, 0.0030)
    bm = bmesh.new(); n, m = 26, 5; R = []                      # the hat: a bent washer, its sides rolled up
    for low in (0, 1):
        for i in range(m + 1):
            q = i / m; row = []
            for j in range(n): a = 2 * math.pi * j / n; x, y = 0.0285 * q * math.cos(a), 0.0215 * q * math.sin(a); row.append(bm.verts.new((x, y + 0.005, 0.1265 + 9.5 * x * x - 3.0 * (y - 0.003) ** 2 + 0.16 * y + (0.0060 * math.exp(-(q / 0.42) ** 4)) - low * 0.0013)))
            R.append(row)
    for g in (R[:m + 1], R[m + 1:]):
        for a, b in zip(g, g[1:]):
            for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j])) if a is not g[0] else bm.faces.new((a[j], b[(j + 1) % n], b[j]))
    for j in range(n): bm.faces.new((R[m][j], R[m][(j + 1) % n], R[2 * m + 1][(j + 1) % n], R[2 * m + 1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("hat"); bm.to_mesh(me); bm.free(); k.keep(add("hat", me, k.PAINT[0], role="dynamic"), 50)
    k.finish("figure")
