"""A small sitting panda figure in glazed clay with a green bamboo stick. An own design."""
from kidkit import *


from plush import *


def build():
    w, k = "ceramic-white-satin", "glaze-panda-black"; b = turned("body", [(0, 0), (0.0135, 0), (0.0155, 0.0006)] + [(0.0225 * math.cos(a), 0.0220 + 0.0215 * math.sin(a)) for a in np.linspace(-0.72, 0.72, 12)] + [(0.0150, 0.0395)] + [(0.0215 * math.cos(a), 0.0560 + 0.0185 * math.sin(a)) for a in np.linspace(-0.62, 1.50, 16)] + [(0, 0.0745)], w, 40, role="dynamic"); smooth(b, 60); b.data.transform(Matrix.Diagonal((1, 0.9, 1, 1))); parts = []
    for s in (-1, 1): parts += [ball("ear", (s * 0.0158, 0.0, 0.0720), (0.0062, 0.0036, 0.0060), k), ball("leg", (s * 0.0150, -0.0150, 0.0080), (0.0080, 0.0125, 0.0077), k, (8, 0, s * 18)), ball("arm", (s * 0.0190, -0.0075, 0.0320), (0.0058, 0.0070, 0.0135), k, (38, s * -22, 0)), patch("eye", b, (s * 0.0082, -0.02, 0.0575), (s * 0.32, -1, 0.06), 0.0046, 0.0060, k, 0.0004, spin=s * -0.5, rings=3, sides=18)]; h, n = on(b, (s * 0.0078, -0.0180, 0.0590), (s * 0.2, -1, 0.1)); parts.append(bead(h + n * 0.0004, n, 0.0014, "plastic-white", 0.3))
    h, n = on(b, (0, 0, 0.0525), (0, -1, 0)); parts.append(ball("nose", h, (0.0026, 0.0014, 0.0017), k)); parts.append(rod("bamboo", bend([(0.0250, -0.0205, 0.010), (0.0190, -0.0205, 0.032), (0.0150, -0.0200, 0.052)], 3), 0.0017, "stem-green", 10))
    for a in (0.3, 1.5): parts.append(ball("leaf", (0.0150 + 0.005 * math.cos(a), -0.0200, 0.052 + 0.005 * math.sin(a)), (0.0062, 0.0010, 0.0020), "stem-green", (0, -math.degrees(a), 0), 2))
    fuse("details", parts); ground(None)
