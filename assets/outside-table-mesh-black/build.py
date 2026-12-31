"""Round deck table of black metal: a top of rings and spokes that light falls through, four curved legs, and a heavy foot for an umbrella under it with a short pole."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "iron-black-satin"


def build():
    R, z = 0.61, 0.72; circle = lambda r, h, n=64: [(r * math.cos(a), r * math.sin(a), h) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    p = [turned("rim", [(R - 0.045, z - 0.010), (R - 0.040, z), (R - 0.006, z), (R, z - 0.006), (R, z - 0.034), (R - 0.008, z - 0.037), (R - 0.012, z - 0.012), (R - 0.045, z - 0.010)], M, 72), turned("hub", [(0.032, z - 0.001), (0.085, z - 0.001), (0.092, z - 0.004), (0.092, z - 0.016), (0.032, z - 0.016), (0.032, z - 0.001)], M, 40)]
    for r in np.linspace(0.135, 0.530, 9): t = 0.007; p.append(turned("ring", [(r - t, z - 0.009), (r - t, z - 0.003), (r + t, z - 0.003), (r + t, z - 0.009), (r - t, z - 0.009)], M, 64 if r > 0.3 else 40))
    for k in range(48):
        a = 2 * math.pi * k / 48; r0 = 0.088 if k % 4 == 0 else 0.23 if k % 2 == 0 else 0.33; p.append(bar("spoke", [(r0 * math.cos(a), r0 * math.sin(a), z - 0.0085), (0.572 * math.cos(a), 0.572 * math.sin(a), z - 0.0085)], 0.009, 0.005, M, across=(-math.sin(a), math.cos(a), 0), r=0.001, corner=1, ease=0))
    for k in range(4):
        q = math.radians(45 + 90 * k); P = lambda r, h: (r * math.cos(q), r * math.sin(q), h); p.append(rod("leg", [P(v[0], v[1]) for v in bend([(R - 0.06, z - 0.03), (R - 0.05, 0.60), (R - 0.18, 0.40), (R - 0.20, 0.22), (R - 0.11, 0.07), (R - 0.045, 0.014)], 5)], 0.0125, M, 10)); p.append(place(turned("foot", [(0, 0), (0.019, 0), (0.021, 0.006), (0.014, 0.018), (0, 0.020)], M, 16), P(R - 0.045, 0)))
        p.append(rod("brace", [P(v[0], v[1]) for v in bend([(R - 0.08, z - 0.03), (0.36, 0.63), (0.28, 0.52), (R - 0.20, 0.32)], 4)], 0.0065, M, 8))
    p.append(rod("low ring", circle(R - 0.205, 0.27, 48), 0.0085, M, 8, closed=True))
    p.append(turned("stand", [(0, 0), (0.225, 0), (0.230, 0.010), (0.222, 0.030), (0.170, 0.052), (0.100, 0.075), (0.050, 0.110), (0.036, 0.150), (0.042, 0.175), (0.030, 0.200), (0.030, 0.330), (0.036, 0.335), (0.036, 0.360), (0.025, 0.362)], M, 56)); p.append(turned("sleeve", [(0.0245, 0.36), (0.0245, 0.74), (0.021, 0.74), (0.021, 0.36)], M, 24)); p.append(place(turned("plug", [(0.022, 0.733), (0, 0.734)], "plastic-black-satin", 24)))
    settle([fuse("table", p)], wall=False)
