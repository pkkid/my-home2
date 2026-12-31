"""Black granite counter with a bow front: follows the vanity's own line, molded edge, oval cut-out, splash along the wall. Underside z=0."""
from bl.common import *
from bathkit import *
from bow import *

STONE, T, OUT, BACK = "granite-black", 0.030, 0.040, 0.265; SINK, A, B = (0.009, 0.020), 0.189, 0.134      # the sink stands where the layout puts it


def ring(inset_, n):
    """Outer edge, points at even angles around the sink so that they match the cut-out."""
    s = np.linspace(-LEN, LEN, 1500); P = on(s, OUT - inset_, 0.055); P = P * (0.340 - inset_) / np.abs(P[:, 0]).max() * [1, 0] + P * [0, 1]; P[:, 1] += (-0.265 + inset_) - P[:, 1].min(); P = np.concatenate([[(P[0, 0], BACK - inset_)], P[P[:, 1] < BACK - inset_], [(P[-1, 0], BACK - inset_)]]); Q = np.concatenate([P, P[:1]]) - SINK
    out = []
    for a in n:                                            # where a ray from the sink meets the edge
        d = np.array([math.cos(a), math.sin(a)]); e = Q[1:] - Q[:-1]; den = d[0] * e[:, 1] - d[1] * e[:, 0]; den[np.abs(den) < 1e-12] = 1e-12; t = (Q[:-1, 0] * e[:, 1] - Q[:-1, 1] * e[:, 0]) / den; u = (Q[:-1, 0] * d[1] - Q[:-1, 1] * d[0]) / den; ok = (t > 0) & (u >= -1e-9) & (u <= 1 + 1e-9); r = t[ok].min(); out.append((SINK[0] + d[0] * r, SINK[1] + d[1] * r))
    return out


def build():
    c = [math.atan2(BACK - SINK[1], k * 0.340 - SINK[0]) for k in (1, -1)]; angles = sorted(set(np.round(list(np.linspace(-math.pi, math.pi, 73)[:-1]) + [a + d for a in c for d in (-0.004, 0, 0.004)], 5)))
    edge = [(0.0110, 0.0), (0.0085, 0.0006), (0.0060, 0.0030), (0.0050, 0.0062), (0.0040, 0.0072), (0.0016, 0.0095), (0.0003, 0.0135), (0.0, 0.0175), (0.0006, 0.0215), (0.0024, 0.0255), (0.0050, 0.0282), (0.0080, 0.0296), (0.0110, 0.0300)]
    hole = lambda g: [(SINK[0] + (A + g) * math.cos(a) * k, SINK[1] + (A + g) * math.sin(a) * k) for a in angles for k in [1 / math.hypot(math.cos(a), math.sin(a) * (A + g) / (B + g))]]
    rings = [lay(hole(g), z) for g, z in ((0.0022, 0.0), (0.0006, 0.0006), (0.0, 0.0022), (0.0, T - 0.0028), (0.0008, T - 0.0008), (0.0028, T))]; top = [lay(ring(i, angles), z) for i, z in edge[::-1]]; o = loft("top", rings + top + [lay(hole(0.0022), 0.0)], STONE, angle=40)
    if sum(p.normal.z * p.area for p in o.data.polygons if p.center.z > T - 1e-4) < 0: o.data.flip_normals()
    harden(o, 40); world_uv(o); s = 0.3385; prof = rrect(2 * s, 0.111 + 0.02, 0.012, 5, 0, T - 0.0205 + 0.0655)          # splash with rounded upper corners
    splash = loft("splash", [[(x, y, max(z, T - 0.001)) for x, z in inset(prof, i)] for i, y in ((0, BACK), (0, BACK - 0.0170), (0.0008, BACK - 0.0190), (0.0025, BACK - 0.0200))], STONE, last=True, angle=40); splash.data.flip_normals() if sum(p.normal.y * p.area for p in splash.data.polygons) > 0 else None; harden(splash, 40); world_uv(splash); fuse("counter", [o, splash])
