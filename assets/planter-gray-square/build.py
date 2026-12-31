"""Square gray planter, wider at the top, with corner posts and panels set back between them, full of violet and yellow pansies."""
from bl.common import *
from planting import *

MAT = "resin-gray-planter"


def build():
    b, t, h = 0.128, 0.160, 0.380; at = lambda z: b + (t - 0.006 - b) * z / h; p = []; w = 0.019
    for s in (-1, 1):
        for u in (-1, 1):
            L = [(z, at(z) - w) for z in (0.0, 0.002, h - 0.030)]; bm = bmesh.new(); R = [[bm.verts.new((s * c + x, u * c + y, z)) for x, y in outline(w - (0.0015 if i == 0 else 0), w - (0.0015 if i == 0 else 0), 0.004, 3)] for i, (z, c) in enumerate(L)]
            for A, B in zip(R, R[1:]):
                for k in range(len(A)): bm.faces.new((A[k], A[(k + 1) % len(A)], B[(k + 1) % len(A)], B[k]))
            bm.faces.new(R[0][::-1]); o = finish("post", bm, MAT, "shell", 30); world_uv(o); p.append(o)
    p.append(prism("panels", [(0.012, at(0.012) - 0.008, at(0.012) - 0.008, 0.004), (h - 0.030, at(h - 0.030) - 0.008, at(h - 0.030) - 0.008, 0.004)], MAT))
    for z0, z1 in ((0.014, 0.050),): p.append(hoop("rail", [(0.0, z0), (-0.0002 - (z1 - z0) * 0.0684 + 0.0010, z1 - 0.001), (0.001, z1), (0.010, z1), (0.010, z0)], at(z0) - 0.0022, at(z0) - 0.0022, 0.003, MAT))
    p.append(hoop("rim", [(0.0010, h - 0.040), (0, h - 0.039), (0, h - 0.0030), (0.0009, h - 0.0009), (0.0030, h), (0.0150, h), (0.0171, h - 0.0009), (0.0180, h - 0.0030), (0.0240, h - 0.060), (0.0300, h - 0.060), (0.0300, h - 0.040)], t, t, 0.008, MAT, corner=5)); fuse("planter", p)
    soil(outline(t - 0.0195, t - 0.0195, 0.006, 5), h - 0.030, seed=2)
    pansies(0.128, True, 30, 5, z=h - 0.026)
