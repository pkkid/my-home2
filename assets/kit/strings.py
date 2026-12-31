"""One straight run of a string of clear bulbs. The cable hangs from small hooks and sags between them, with a bulb at the lowest point of every sag."""
import sys
from bl.common import *
from porchkit import *

RUBBER = "rubber-black"


def run(length, bulbs, sag=0.030, seed=1):
    r = random.Random(seed); step = length / bulbs; top = -0.0185; C, p, g, f = [], [], [], []; n = 14; k_ = 1.0
    S = [sag * r.uniform(0.85, 1.15) for _ in range(bulbs)]
    for b in range(bulbs): C += [(-length / 2 + (b + i / n) * step, 0, top - S[b] * (1 - (2 * i / n - 1) ** 2)) for i in range(n)]
    C.append((length / 2, 0, top)); C[0] = (-length / 2 + 0.0001, 0, top); C[-1] = (length / 2 - 0.0001, 0, top)
    for y in (-0.0019, 0.0019): p.append(rod("cable", [(x, y, z) for x, y0, z in C], 0.0021, RUBBER, 7))
    for b in range(bulbs + 1):                                           # hook screwed into the beam above, open toward the front
        x = min(max(-length / 2 + b * step, -length / 2 + 0.006), length / 2 - 0.006); p.append(rod("hook", [(x, 0.0030, 0.0), (x, 0.0030, -0.0070)] + [(x, 0.0080 * math.sin(a), top + 0.0030 + 0.0078 * math.cos(a)) for a in (math.radians(15 + 27 * i) for i in range(11))], 0.0013, "metal-black-powder", 7)); p.append(place(turned("collar", [(0.0045, 0.0), (0.0045, -0.0010), (0.0030, -0.0016), (0.0014, -0.0016)], "metal-black-powder", 12), (x, 0.0030, 0)))
    prof = [(11.0, -4), (11.4, 2)] + [tuple(v) for v in bend([(12.0, 6), (15.0, 18), (19.0, 32), (22.2, 44), (22.6, 53), (19.0, 62), (11.0, 68)], 3)] + [(4.5, 70.5), (0, 71)]
    wires = [[(-5.5, 0, 22), (-6.5, 1, 46), (-4.0, 1.5, 49.5), (-1.8, 1, 46), (0, -1, 26), (1.8, 1, 46), (4.0, 1.5, 49.5), (6.5, 1, 46), (5.5, 0, 22)]]
    for b in range(bulbs):
        x = -length / 2 + (b + 0.5) * step; z = top - S[b]; tilt = Vector((r.gauss(0, 0.035), r.gauss(0, 0.045), -1)).normalized(); at = Vector((x, 0, z)); q = []
        q.append(turned("socket", [(0, -0.0045), (0.0062, -0.0042), (0.0080, -0.0020), (0.0080, 0.0030), (0.0088, 0.0060), (0.0130, 0.0100), (0.0148, 0.0140), (0.0148, 0.0170), (0.0140, 0.0178), (0.0148, 0.0186), (0.0148, 0.0216), (0.0140, 0.0224), (0.0148, 0.0232), (0.0148, 0.0262), (0.0140, 0.0270), (0.0152, 0.0280), (0.0158, 0.0400), (0.0150, 0.0408), (0.0126, 0.0408), (0.0122, 0.0340)], RUBBER, 20)); turn_all(q, Matrix.Translation(at) @ tilt.to_track_quat("Z", "Y").to_matrix().to_4x4()); p += q
        G, F, H = filament_bulb(at + tilt * 0.0405, tilt, prof, wires, segments=22, wire=0.0008); g.append(G); f += F; p += H
    fuse("cable", p); fuse("bulb-glass", g); fuse("bulbs", f)["role"] = "light"
