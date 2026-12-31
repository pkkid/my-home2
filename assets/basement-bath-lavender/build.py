"""Tall artificial lavender in a long slate gray tub."""
from bl.common import *
from potted import *
import bathkit as B


def build():
    P = [(0.0, 0.10, 0.052), (0.004, 0.103, 0.055), (0.10, 0.125, 0.070), (0.116, 0.130, 0.075), (0.120, 0.127, 0.072), (0.112, 0.120, 0.065), (0.095, 0.115, 0.060)]
    B.loft("pot", [[(x, y, z) for x, y in B.oval(a, b, 40, p=2.6)] for z, a, b in P], "paint-3d434a", first=True, last=True, angle=40)
    G, F = Green(), Green(); r = random.Random(8); thin = curve_of([(0, 0.8), (0.5, 1.0), (1, 0.04)]); E = Green()
    for i in range(150):
        a = r.uniform(0, 6.283); q = math.sqrt(r.random()); foot = Vector((0.10 * q * math.cos(a), 0.050 * q * math.sin(a), 0.094)); out = Vector((math.cos(a), math.sin(a) * 0.6, 0)); L = r.uniform(0.13, 0.25); s = Vector((-out.y, out.x, 0)).normalized()
        G.leaf(foot, (out * (0.25 + 0.5 * q) + UP).normalized(), s.cross(out * 0.4 + UP).normalized(), L, 0.0050, thin, r.randrange(999), nx=1, ny=5, fold=0.3, droop=0.75, thick=0.0005)
    for i in range(26):
        a = i * GOLD; q = math.sqrt((i + 0.5) / 26); foot = Vector((0.09 * q * math.cos(a), 0.045 * q * math.sin(a), 0.094)); out = Vector((math.cos(a), math.sin(a) * 0.55, 0)); H = r.uniform(0.21, 0.33); top = foot + UP * H + out * H * (0.12 + 0.55 * q); e, d = E.stalk([foot, foot.lerp(top, 0.5) + UP * H * 0.08, top], 0.0014, 0.0009)[:2]; x = d.orthogonal().normalized(); y = d.cross(x)
        for j in range(9):
            z = 0.075 * j / 8; k = 1 - 0.5 * j / 8
            for m in range(4): w = m * math.pi / 2 + j * 0.8 + i; s = x * math.cos(w) + y * math.sin(w); F.leaf(e - d * 0.070 + d * z, s * 0.75 + d * 0.65, d - s * 0.6, 0.0115 * k, 0.0075 * k, OVAL, r.randrange(999), nx=1, ny=2, fold=0.5, droop=-0.5, thick=0.0008, follow=True)
    lv = G.done("leaves", "leaf-grass-soft")
    for l in lv.data.uv_layers[0].data: l.uv = l.uv * 1.7
    E.done("stems", "stem-green"); F.done("flowers", "petal-lavender")
