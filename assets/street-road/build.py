"""The road: worn light asphalt with a crown, soft uneven edges, a few cracks and repairs, and the joint where our driveway meets it. In house coordinates."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from ground import *

ROAD, PATCH, TAR = "asphalt-road-worn", "asphalt-patch-gray", "paint-403d3b"; DRIVE = (-10.05, -1.15, -16.3)      # our driveway ends here


def build():
    rnd = random.Random(7); wave = lambda x, s: 0.55 * math.sin(x * 0.61 + s) + 0.45 * math.sin(x * 1.73 + 2.1 * s) + 0.25 * math.sin(x * 4.9 + s * 3)
    def edge(y, way, s):
        out, x = [], -125.0
        while x < 125: close = -21 < x < 27 and way > 0; out.append((x, y + way * (0.10 + 0.05 * wave(x, s) + (rnd.uniform(-0.014, 0.014) if close else 0)))); x += rnd.uniform(0.07, 0.14) if close else 0.5 if -45 < x < 50 else 2.0
        return out + [(125.0, y + way * 0.1)]
    near = edge(NEAR, 1, 0.4); x0, x1, y = DRIVE; a = [p for p in near if p[0] < x0 - 0.35]; b = [p for p in near if p[0] > x1 + 0.35]; mouth = [(x0 - 0.16, y - 0.10), (x0, y)] + [(x0 + (x1 - x0) * i / 12, y) for i in range(1, 12)] + [(x1, y), (x1 + 0.16, y - 0.10)]
    outline = a + mouth + b + edge(FAR, -1, 1.9)[::-1]; areas = [([(x0, y - 0.035), (x1, y - 0.035), (x1, y - 0.0005), (x0, y - 0.0005)], 2)]
    def patch(P):                                                    # a repaired piece with a thin line of tar around it
        c = sum((V(p) for p in P), V((0, 0))) / len(P); areas.append((P, 2)); areas.append(([c + (V(p) - c) * (1 - 0.016 / (V(p) - c).length) for p in P], 1))
    def rough(P): out = []; [out.extend([V(p).lerp(V(q), i / 5) + V((rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02))) * (i > 0) for i in range(5)]) for p, q in zip(P, P[1:] + P[:1])]; return out
    patch(rough([(8.6, -22.9), (9.75, -22.95), (9.8, -18.5), (8.65, -18.45)])); patch(rough([(-22.4, -18.6), (-20.2, -18.5), (-20.1, -17.35), (-22.3, -17.3)])); patch(rough([(30.5, -21.4), (33.6, -21.5), (33.5, -20.2), (30.6, -20.3)]))
    def crack(P, w, wob=0.05, step=0.22):
        q = curve(P, step); q = [p + V((rnd.gauss(0, wob * 0.5), rnd.gauss(0, wob * 0.5))) for p in q]; n = len(q); areas.append((ribbon(q, [w * rnd.uniform(0.5, 1.3) * min(1, 0.25 + 4 * min(i, n - 1 - i) / n) for i in range(n)]), 2))
    for x, w, y0, y1 in ((-31, 0.012, -23.3, -17), (-15.4, 0.010, -22.9, -16.9), (-5.2, 0.007, -19.6, -16.9), (3.7, 0.011, -23.2, -17.1), (14.6, 0.010, -23.1, -18.2), (22.9, 0.012, -22.6, -16.9), (39, 0.012, -23.2, -17)): d = rnd.uniform(-0.6, 0.6); crack([(x, y1), (x + d * 0.4 + 0.12, y1 + (y0 - y1) * 0.35), (x + d * 0.6 - 0.10, y1 + (y0 - y1) * 0.7), (x + d, y0)], w)
    crack([(-13.8, -20.0), (-9, -20.12), (-4.5, -19.98), (0.5, -20.1), (3.0, -20.04)], 0.009, 0.03, 0.35); crack([(10.6, -20.1), (15, -20.0), (21, -20.15), (26, -20.05)], 0.009, 0.03, 0.35)      # where the two lanes were laid side by side
    crack([(-5.0, -18.3), (-3.6, -18.0), (-2.4, -18.35)], 0.005); crack([(4.0, -19.0), (5.4, -18.6), (6.4, -18.9)], 0.005); crack([(-15.2, -18.6), (-16.6, -18.9), (-18.2, -18.6)], 0.006)
    ys = [-16.95, -17.7, -18.8, -20.1, -21.4, -22.5, -23.3]; xs = [i * 3.0 for i in range(-15, 17)] + [s * x for s in (-1, 1) for x in range(54, 125, 5)] + [-49]; spots = [(x + (0.013 if j % 2 else 0), y + 0.007 * (i % 3)) for i, x in enumerate(xs) for j, y in enumerate(ys)]
    sheet("road", outline, road, (ROAD, PATCH, TAR), areas, spots, skirt=(0.045, 0.045, lambda p: abs(p.x) < 124.5 and not (x0 - 0.001 < p.x < x1 + 0.001 and p.y > y - 0.001)))
