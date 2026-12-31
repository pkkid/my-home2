"""Black cast metal armchair for the patio: a back of crossed bars with a curved top, scrolled arms, and curled feet."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "iron-black-satin"


def build():
    w = 0.29; P = []; lean = lambda z: 0.235 + max(0, z - 0.40) * 0.27                                                       # y of the back at a height
    for s in (-1, 1):
        x = s * w
        P.append(rod("back-post", [(x, 0.33, 0.012), (x, 0.262, 0.22), (x, lean(0.42), 0.42), (x, lean(0.66), 0.66), (x, lean(0.84), 0.84)], 0.0125, M, 8))
        arm = [(x, lean(0.66), 0.655), (x, 0.12, 0.665), (x, -0.10, 0.655), (x, -0.23, 0.640)] + [(x, -0.23 - 0.030 * math.sin(a), 0.610 + 0.030 * math.cos(a)) for a in (0.5, 1.2, 2.0, 2.8, 3.6, 4.4)]
        P.append(bar("arm", bend(arm[:4], 4) + [V(p) for p in arm[4:]], 0.034, 0.012, M, across=(1, 0, 0), r=0.004, corner=2))
        P.append(rod("front-leg", bend([(x, -0.17, 0.640), (x, -0.255, 0.54), (x, -0.245, 0.42), (x, -0.205, 0.22), (x, -0.235, 0.07), (x, -0.285, 0.014)], 3), 0.0125, M, 8))
        P.append(rod("side-curl", [V((x, -0.02 + a, 0.52 + b)) for a, b in scroll(0, 0, 0.088, 0.018, -90, 400, 22)], 0.0065, M, 6))
        P.append(rod("side-rail", [(x, -0.245, 0.415), (x, 0.238, 0.415)], 0.011, M, 8))
        for y in (0.33, -0.285): P.append(place(turned("foot", [(0, 0), (0.017, 0), (0.019, 0.006), (0.013, 0.018), (0, 0.02)], M, 12), (x, y, 0)))
    P.append(rod("brace", bend([(-w, -0.215, 0.24), (0, 0.03, 0.27), (w, -0.215, 0.24)], 6), 0.007, M, 6)); P.append(rod("brace", bend([(-w, 0.262, 0.24), (0, 0.03, 0.27), (w, 0.262, 0.24)], 6), 0.007, M, 6))
    top = lambda x: 0.84 + 0.065 * (1 - (x / w) ** 2); P.append(rod("crest", [(x, lean(top(x)), top(x)) for x in np.linspace(-w, w, 15)], 0.0125, M, 8)); P.append(rod("low", [(-w, lean(0.47), 0.47), (w, lean(0.47), 0.47)], 0.009, M, 6))
    def crossing(sign):                                                                                                       # flat bars crossed within the frame of the back
        for c in np.arange(-0.9, 1.6, 0.135):
            Q = [(x, z) for x in np.linspace(-w, w, 60) for z in [0.47 + (sign * x + c) * 1.0] if 0.47 <= z <= top(x)]
            if len(Q) > 3: a, b = Q[0], Q[-1]; o = 0.003 * sign; P.append(flat_bar("lattice", [(a[0], lean(a[1]) + o, a[1]), (b[0], lean(b[1]) + o, b[1])], 0.018, 0.005, M, (0, 0.27, 1)))
    crossing(1); crossing(-1)
    P.append(rod("seat-front", [(-w, -0.245, 0.415), (w, -0.245, 0.415)], 0.011, M, 8)); P.append(rod("seat-back", [(-w, 0.238, 0.415), (w, 0.238, 0.415)], 0.011, M, 8))
    for i in range(1, 9): y = -0.245 + 0.483 * i / 9; P.append(flat_bar("slat", [(x, y, 0.418 - 0.012 * math.sin(math.pi * (x + w) / (2 * w))) for x in np.linspace(-w, w, 7)], 0.030, 0.006, M, (0, 1, 0)))
    o = fuse("chair", P); o["role"] = "dynamic"; middle([o])
