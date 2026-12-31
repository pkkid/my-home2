"""Cream dining chair with a wide rolled crest, an open oval splat, a dished dark wood seat, turned front legs, and swept back legs."""
from bl.common import *
from tablekit import *
C, S = "paint-furniture-cream", "wood-cherry-umber"
POST = [(0.262, 0.000, 0.030), (0.222, 0.140, 0.036), (0.196, 0.300, 0.044), (0.188, 0.430, 0.048), (0.196, 0.540, 0.044), (0.222, 0.680, 0.036), (0.258, 0.820, 0.030), (0.280, 0.900, 0.027)]
def back(z):
    for (y0, z0, _), (y1, z1, _) in zip(POST, POST[1:]):
        if z <= z1: return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    (y0, z0, _), (y1, z1, _) = POST[-2:]; return y1 + (z - z1) * (y1 - y0) / (z1 - z0)


def build():
    parts = []; line = smooth_line(POST, 20); half = lambda z: 0.180 + 0.018 * max(0, (z - 0.43) / 0.47)
    for s in (-1, 1): parts.append(bar("post", [(s * half(z), y, z) for y, z, _ in line], [0.027] * len(line), [d for _, _, d in line], C, across=(1, 0, 0), r=0.006, ease=0.0015, seed=3 + s))
    bow = lambda x: 0.034 * (1 - (x / 0.24) ** 2); R = []; n = 28                 # the crest: broad in the middle, its ends curl back and down
    for i in range(n + 1):
        x = 0.238 * (2 * i / n - 1); e = abs(x) / 0.238; h = 0.082 - 0.030 * e ** 2.2 if e < 0.97 else 0.030; mid = 0.925 + 0.014 * (1 - e * e) - 0.012 * e ** 5; t = 0.026; q = []
        for a, b in rect(h, t, 0.010, 3): z = mid + a; roll = 0.018 * max(0, a / 0.041) ** 2; q.append((x, back(z) + bow(x) - 0.006 + b + roll + 0.020 * max(0, e - 0.75) * 2, z))
        R.append(q)
    parts.append(loft("crest", R, C, seed=8, angle=50))
    P = [(x, back(0.600) + bow(x) * 0.7, 0.600) for x in np.linspace(-0.184, 0.184, 11)]; parts.append(bar("rail", P, 0.040, 0.020, C, across=(0, 0, 1), r=0.005, ease=0, seed=12))
    loop = []; m = 36                                          # the splat is one flat ring, wide above and narrow below
    for i in range(m):
        a = 2 * math.pi * i / m; z = 0.752 + 0.146 * math.sin(a); w = 0.074 + 0.030 * math.sin(a); x = w * math.cos(a); d = Vector((math.cos(a) / w, 0, math.sin(a) / 0.146)).normalized(); q = []
        for u, v in rect(0.030 + 0.012 * abs(math.sin(a)) ** 3, 0.013, 0.004, 2): p = Vector((x, 0, z)) + d * u; q.append((p.x, back(p.z) + bow(p.x) * 0.85 + v, p.z))
        loop.append(q)
    parts.append(loft("splat", loop, C, closed=True, caps=False, seed=21, angle=40))
    front, rear, w0, w1 = -0.235, 0.185, 0.222, 0.190                              # seat frame and seat
    for s in (-1, 1): parts.append(bar("side", [(s * (w0 - 0.035), front + 0.04, 0.405), (s * (w1 - 0.012), rear, 0.405)], 0.055, 0.020, C, across=(0, 0, 1), r=0.003, ease=0, seed=31 + s))
    parts.append(bar("apron", [(-w0 + 0.04, front + 0.035, 0.405), (w0 - 0.04, front + 0.035, 0.405)], 0.055, 0.020, C, across=(0, 0, 1), r=0.003, ease=0, seed=35))
    LEG = [(0, 0), (0.0125, 0), (0.0145, 0.004), (0.0150, 0.030), (0.0110, 0.040), (0.0140, 0.050), (0.0130, 0.058), (0.0155, 0.120), (0.0195, 0.230), (0.0205, 0.290), (0.0165, 0.316), (0.0135, 0.322), (0.0195, 0.332), (0.0195, 0.342), (0.0150, 0.350), (0.0150, 0.376), (0, 0.376)]
    for s in (-1, 1):
        x, y = s * (w0 - 0.030), front + 0.032; parts.append(place(turned("leg", LEG, C, segments=20), (x, y, 0))); parts.append(box("block", (x - 0.021, y - 0.021, 0.372), (x + 0.021, y + 0.021, 0.434), C, bevel=0.003))
        parts.append(rod("stretch", [(x, y, 0.165), (s * 0.187, back(0.165) - 0.004, 0.165)], 0.0095, C, 12))
    parts.append(rod("stretch", [(-0.189, -0.02, 0.165), (0.189, -0.02, 0.165)], 0.0095, C, 12)); parts.append(rod("stretch", [(-0.183, back(0.250), 0.250), (0.183, back(0.250), 0.250)], 0.0095, C, 12)); ground(fuse("chair-frame", parts))
    n, m = 22, 20; V = []; edge = lambda t: w0 + 0.006 - (w0 - w1) * t                 # the seat, dished where one sits, with round edges
    top = lambda x, y: 0.459 - 0.013 * math.exp(-((abs(x) - 0.085) / 0.075) ** 2 - ((y - 0.03) / 0.13) ** 2) - 0.004 * max(0, (-0.12 - y) / 0.13) ** 2; rows = []
    for j in range(m + 1):
        t = j / m; y = front - 0.012 + (rear + 0.018 - front) * t; w = edge(t) - (0.020 * (1 - min(1, t / 0.08)) ** 2) - (0.016 * (1 - min(1, (1 - t) / 0.08)) ** 2); e = 0.009 if j in (0, m) else 0; q = [(w * (1 - 2 * i / n), y, top(w * (1 - 2 * i / n), y) - e - (0.007 if i in (0, n) else 0)) for i in range(n + 1)]
        rows.append(q + [(-w, y, 0.436), (-w + 0.004, y, 0.4325), (w - 0.004, y, 0.4325), (w, y, 0.436)])
    o = loft("seat", rows, S, seed=5, angle=45); grain(o, "y", 5)
