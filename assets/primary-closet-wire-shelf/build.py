"""White wire shelf: thin wires from front to back, three thicker ones across, a turned-down front edge. Origin: middle of the underside."""
from bl.common import *
from bathkit import *
M = "plastic-white"


def build():
    x, d = .393, .20; P = [rod("long", [(-x, y, z), (x, y, z)], .0032, M, 8) for y, z in ((-d + .0032, .0032), (-d + .0032, .0265), (.02, .0235), (d - .0032, .0235))]
    for k in range(31): u = -x + .012 + k * (2 * x - .024) / 30; P.append(rod("wire", [(u, d - .001, .0290), (u, -d + .0060, .0290), (u, -d + .0018, .0275), (u, -d + .0018, .0020)], .0015, M, 5))
    for s in (-1, 1): P.append(box("clip", (s * x, d - .035, .008), (s * (x - .010), d, .022), M, .001)); P.append(box("clip", (s * x, -d, 0), (s * (x - .010), -d + .030, .022), M, .001))
    fuse("shelf", P)
