"""Folding photo screen: three panels of orange birch with arched heads, five pictures in each. The pictures are landscapes, because the real ones show the family."""
from shapes import *

M, W, H = "wood-birch-amber", 0.300, 1.740


def panel(k):
    h = W / 2; s, pw, ph, gap = 0.046, 0.208, 0.262, 0.060; arch = lambda x: H - 0.055 * (x / h) ** 2; t = 0.0105; p = []
    head = [(-h, 1.665)] + [(h, 1.665)] + [(x, arch(x)) for x in [h - W * i / 14 for i in range(15)]]; p.append(grain(extrude("head", head, 2 * t, M, at=-t, bevel=0.003), "x", 3 + k)); low = 0.110
    for q in (-1, 1): p.append(board("stile", (q * h, -t, 0), (q * (h - s), t, 1.665), M, "z", 0.003, 10 + 2 * k + q))
    zs = [low + i * (ph + gap) for i in range(6)]
    for i, z in enumerate(zs): p.append(board("rail", (-h + s, -t, z - gap if i else 0.035), (h - s, t, z if i < 5 else 1.6655), M, "x", 0.002, 30 + 7 * k + i))
    pics = []
    for i in range(5):
        z = zs[i]; u, v = (k + 0.008) / 3, (i + 0.006) / 5; du, dv = 0.984 / 3, 0.988 / 5
        for y, back in ((-0.003, 0), (0.003, 1)):
            q = [(-pw / 2 - 0.001, y, z), (pw / 2 + 0.001, y, z), (pw / 2 + 0.001, y, z + ph), (-pw / 2 - 0.001, y, z + ph)]; T = [(u, v), (u + du, v), (u + du, v + dv), (u, v + dv)]; me = bpy.data.meshes.new("pic"); me.from_pydata(q[::-1] if back else q, [], [(0, 1, 2, 3)]); l = me.uv_layers.new(name="UVMap")
            for d, c in zip(l.data, T[::-1] if back else T): d.uv = c
            pics.append(add("pic", me, "print-dining-screen" if not back else "paper-cover-black"))
    return p, pics


def build():
    pts = [(-0.392, -0.013), (-0.107, -0.103), (0.103, 0.102), (0.393, 0.027)]; A, B = [], []
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector(a), Vector(b); m = (a + b) / 2; M4 = Matrix.Translation((m.x, m.y, 0)) @ Matrix.Rotation(math.atan2(b.y - a.y, b.x - a.x), 4, "Z"); p, q = panel(k)
        for o in p + q: o.data.transform(M4)
        A += p; B += q
    for (x, y), side in zip(pts[1:3], (0.013, -0.013)): A += [rod("hinge", [(x, y + side, z - 0.03), (x, y + side, z + 0.03)], 0.004, "metal-brass-antique", 10) for z in (0.25, 0.85, 1.45)]
    for o in A: o["role"] = "shell"
    fuse("screen", A); fuse("pictures", B)
