"""Five pointed star of folded black metal inside a double ring, for a wall."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "iron-black-satin"


def build():
    R = 0.268; circle = lambda r, y: [(r * math.cos(a), y, r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)]; p = [rod("ring", circle(R, -0.012), 0.012, M, 10, closed=True), rod("ring", circle(R - 0.045, -0.012), 0.006, M, 8, closed=True)]
    for k in range(20): a = 2 * math.pi * (k + 0.5) / 20; p.append(rod("dot", [((R - 0.041) * math.cos(a), -0.012, (R - 0.041) * math.sin(a)), ((R - 0.009) * math.cos(a), -0.012, (R - 0.009) * math.sin(a))], 0.0045, M, 6))
    q = [((0.215 if k % 2 == 0 else 0.086) * math.sin(math.pi * k / 5), (0.215 if k % 2 == 0 else 0.086) * math.cos(math.pi * k / 5)) for k in range(10)]
    bm = bmesh.new(); f, b = bm.verts.new((0, -0.055, 0)), bm.verts.new((0, -0.006, 0)); E = [bm.verts.new((x, -0.012, z)) for x, z in q]
    for k in range(10): bm.faces.new((f, E[k], E[(k + 1) % 10])); bm.faces.new((b, E[(k + 1) % 10], E[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = finish("star", bm, M, "dynamic", 10); world_uv(o); p.append(o); settle([fuse("star", p)])
