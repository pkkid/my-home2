"""Runner in gray and cream: a thin woven mat with a dark bound edge. The picture covers half and is mirrored."""
from appliance import *


def build():
    W, D, H = 3.13, 0.62, 0.0085; prof = [(0.0, 0.0), (-0.0012, 0.0030), (0.0, 0.0066), (0.0035, 0.0085), (0.0070, 0.0086), (0.0105, 0.0072), (0.0140, 0.0074)]    # inset, height: the bound edge, then the mat
    nx, ny = 64, 14; bm = bmesh.new(); L = bm.loops.layers.uv.new("UVMap")
    xs = [-W / 2 + a for a, _ in prof] + [-W / 2 + 0.014 + (W - 0.028) * i / nx for i in range(1, nx)] + [W / 2 - a for a, _ in reversed(prof)]; ys = [-D / 2 + a for a, _ in prof] + [-D / 2 + 0.014 + (D - 0.028) * i / ny for i in range(1, ny)] + [D / 2 - a for a, _ in reversed(prof)]
    hx = [h for _, h in prof] + [0.0074] * (nx - 1) + [h for _, h in reversed(prof)]; hy = [h for _, h in prof] + [0.0074] * (ny - 1) + [h for _, h in reversed(prof)]
    def z(i, j): h = min(hx[i], hy[j]); return h if h < 0.0072 else h + 0.0007 * max(0.0, math.sin(xs[i] * 5.1 + 0.6) * math.cos(ys[j] * 6.3 + xs[i] * 1.7)) * (1 if 6 < i < len(xs) - 7 else 0.4)
    V = [[bm.verts.new((x, y, z(i, j))) for j, y in enumerate(ys)] for i, x in enumerate(xs)]; mid = len(xs) // 2
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
            for l in f.loops: x, y = l.vert.co.x, l.vert.co.y; l[L].uv = ((W / 2 - abs(x)) / 1.565 * 0.999 + 0.0005, (y + D / 2) / D * 0.998 + 0.001)
    me = bpy.data.meshes.new("rug"); bm.to_mesh(me); bm.free(); smooth(add("rug", me, "rug-floral-gray"), 60)
