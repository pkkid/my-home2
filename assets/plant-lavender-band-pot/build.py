"""Lavender in flower in a small sand colored pot with a blue glazed rim."""
from bl.common import *
from potted import *


def build():
    o = turned("pot", [(0, 0.0004), (0.036, 0.0004), (0.0385, 0.0022), (0.0450, 0.030), (0.0490, 0.076), (0.0486, 0.0785), (0.0470, 0.0795), (0.0452, 0.0785), (0.0445, 0.075), (0.0425, 0.050)], "ceramic-blue-band", segments=40, angle=40, role="dynamic"); uv = o.data.uv_layers["UVMap"]
    for p in o.data.polygons:                                  # the glaze line lies level around the pot
        for l in p.loop_indices: uv.data[l].uv[1] = 0.02 + 0.96 * o.data.vertices[o.data.loops[l].vertex_index].co.z / 0.0800
    soil(0.068, 0.0435, 5); B, S, P = Green(), Green(), Green(); r = random.Random(3); n = 20; thin = curve_of([(0, 0.6), (0.4, 1.0), (0.8, 0.7), (1, 0.05)])
    for i in range(n):
        t = math.sqrt((i + 0.5) / n); a = i * GOLD + r.uniform(-0.2, 0.2); o = Vector((math.cos(a), math.sin(a), 0)); foot = o * 0.026 * t + UP * 0.066; H = r.uniform(0.098, 0.128) * (1.05 - 0.25 * t); top = foot + UP * H + o * H * (0.08 + 0.34 * t); e, d = S.stalk([foot, foot.lerp(top, 0.5) + UP * H * 0.10, top], 0.0010, 0.0007, 4, 5); x = d.orthogonal().normalized(); y = d.cross(x)
        for j in range(6):                                     # leaves on the lower half
            w = j * GOLD + i; q = 0.05 + 0.085 * j; s = x * math.cos(w) + y * math.sin(w); l = r.uniform(0.026, 0.038); B.leaf(foot.lerp(top, q) + UP * H * 0.2 * q * (1 - q) * 2, s * 0.65 + d, d - s * 0.5, l, 0.0036, thin, r.randrange(999), nx=1, ny=3, fold=0.35, droop=0.35, thick=0.0005, follow=True)
        for j in range(8):                                     # the flower spike in whorls
            z = 0.034 * j / 7; k = 1 - 0.55 * j / 7
            for m in range(4): w = m * math.pi / 2 + j * 0.8 + i; s = x * math.cos(w) + y * math.sin(w); P.leaf(e - d * 0.030 + d * z, s * 0.75 + d * 0.65, d - s * 0.6, 0.0085 * k * r.uniform(0.9, 1.15), 0.0062 * k, OVAL, r.randrange(999), nx=1, ny=2, fold=0.5, droop=-0.5, thick=0.0008, follow=True)
    B.done("leaves", "leaf-lavender"); S.done("stems", "stem-green"); P.done("flowers", "petal-lavender")
