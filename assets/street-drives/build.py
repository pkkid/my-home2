"""Driveways, walks, and planting beds of the houses around. In house coordinates, see the places of the houses in assets/street-kit/layout.json."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from ground import *

DARK, PATCH, WALK, SOIL = "asphalt-driveway", "asphalt-patch-gray", "concrete-slab-gray", "soil-mulch"


def build():
    rnd = random.Random(3); inch = lambda P, k=0.012: [V(p) + V((rnd.uniform(-k, k), rnd.uniform(-k, k))) for p in P]
    def side(P, step=0.5): return [V(a).lerp(V(b), i / n) for a, b in zip(P, P[1:]) for n in [max(1, round((V(b) - V(a)).length / step))] for i in range(n)] + [V(P[-1])]
    def pad(name, P, mat, lift, skirt=(0.03, 0.05)):
        lo, hi = [min(p[i] for p in P) for i in (0, 1)], [max(p[i] for p in P) for i in (0, 1)]; spots = [(lo[0] + i * 1.3 + 0.01, lo[1] + j * 1.3) for i in range(1, int((hi[0] - lo[0]) / 1.3) + 1) for j in range(1, int((hi[1] - lo[1]) / 1.3) + 1)]
        sheet(name, P, lambda x, y: land(x, y) + lift, (mat,), spots=spots, skirt=(*skirt, lambda p: True))
    def drive(name, x, w, house, street, mat):                     # from the garage to the road, wider at the road
        s = 1 if house > street else -1; h = w / 2; y = lambda k: street + s * k; l = curve([(x - h - 1.1, y(0)), (x - h - 0.42, y(0.9)), (x - h - 0.05, y(2.6)), (x - h, y(4.5)), (x - h, house)], 0.5); r = curve([(x + h, house), (x + h, y(4.5)), (x + h + 0.05, y(2.6)), (x + h + 0.42, y(0.9)), (x + h + 1.1, y(0))], 0.5); pad(name, inch(l) + inch(r), mat, 0.022)
    def bed(name, P): Q = curve(P + P[:1], 0.35)[:-1]; pad(name, inch(Q, 0.03), SOIL, 0.035, (0.05, 0.06))
    def walk(name, line, w): pad(name, ribbon(curve(line, 0.6), w), WALK, 0.03, (0.006, 0.06))
    drive("drive-blue", -16.75, 3.3, -31.15, FAR + 0.13, DARK); drive("drive-butter", 5.28, 5.3, -31.65, FAR + 0.13, PATCH); drive("drive-red", 18.8, 3.0, -34.45, FAR + 0.13, DARK); drive("drive-white", -29.5, 3.1, -1.65, NEAR - 0.13, DARK); drive("drive-cream", 41.3, 3.2, 3.0, NEAR - 0.13, PATCH)
    walk("walk-blue", [(-10.0, -28.2), (-10.1, -27.2), (-11.4, -26.75), (-13.4, -26.8), (-15.0, -26.8)], 1.1); walk("walk-butter", [(9.45, -30.55), (9.4, -29.6), (8.7, -29.0), (7.98, -28.9)], 1.15); walk("walk-red", [(27, -27.45), (27, -25.6), (27, FAR + 0.02)], 1.15); walk("walk-white", [(-26.45, -3.45), (-26.6, -4.3), (-27.3, -4.7), (-27.98, -4.75)], 1.1); walk("walk-cream", [(34, -4.3), (34.1, -5.6), (35.6, -6.2), (38, -6.2), (39.68, -6.2)], 1.1)
    bed("bed-blue-a", [(-5.4, -30.3), (-5.2, -28.9), (-6.6, -28.75), (-8.55, -28.9), (-8.6, -30.3)]); bed("bed-blue-b", [(-14.6, -30.3), (-14.5, -28.95), (-13.0, -28.7), (-11.45, -28.9), (-11.4, -30.3)]); bed("bed-butter", [(10.6, -31.4), (10.7, -30.2), (12.8, -29.9), (15.6, -30.1), (16.2, -31.2), (15.9, -31.45)])
    bed("bed-red-a", [(22.0, -29.3), (22.1, -28.0), (23.8, -27.8), (25.8, -28.0), (25.85, -29.3)]); bed("bed-red-b", [(28.15, -29.3), (28.2, -28.0), (30.2, -27.8), (31.9, -28.0), (32.1, -29.3)]); bed("bed-white", [(-24.9, -1.7), (-24.8, -2.9), (-22, -3.1), (-19.0, -2.9), (-18.2, -1.9), (-18.4, -1.55)]); bed("bed-cream-a", [(29.0, -2.6), (28.9, -3.8), (31, -4.0), (32.7, -3.8), (32.75, -2.6)]); bed("bed-cream-b", [(35.25, -2.6), (35.3, -3.8), (37, -4.0), (38.9, -3.8), (39.0, -2.6)])
    from bl.common import join
    join("drives", [o for o in bpy.data.objects if o.type == "MESH"])
