"""Small flat-woven rug: black with ivory bands, thin and firm, sides bound in black."""
from bl.common import *
import numpy as np


def rug(name, W, D, H, mat, r=.006, lift=.0010, seed=1, edge=.0035):
    """A thin slab with soft edges and rounded corners, a little uneven like a real rug on a wooden floor. uv 0 to 1 seen from above."""
    xs = np.linspace(-1, 1, 29); ys = np.linspace(-1, 1, 17); rng = np.random.default_rng(seed); p = rng.uniform(0, 6.28, 8); k = rng.uniform(3, 9, (4, 2))
    def wave(x, y): return sum(math.sin(k[i][0] * x + p[i]) * math.sin(k[i][1] * y + p[i + 4]) for i in range(4)) / 4
    bm = bmesh.new(); u = bm.loops.layers.uv.new("UVMap")
    def spot(x, y, inset, z):                                   # x, y from -1 to 1 on the outline of a rounded rectangle
        a, b = W / 2 - inset, D / 2 - inset; X, Y = x * a, y * b; q = max(r - inset, .0005); ox, oy = abs(X) - (a - q), abs(Y) - (b - q)
        if ox > 0 and oy > 0:
            m = math.hypot(ox, oy); f = min(1, q / m) if m > 0 else 1; X, Y = math.copysign(a - q + ox * f, X), math.copysign(b - q + oy * f, Y)
        return bm.verts.new((X, Y, z + (wave(X, Y) * lift if z > .004 else 0)))
    # columns close to the edge keep the corner round
    c = lambda n, half: sorted({*[v for v in n], *[s * (1 - e / half) for s in (-1, 1) for e in (r * .3, r * .65, r)]}); xs, ys = c(xs, W / 2), c(ys, D / 2)
    top = [[spot(x, y, edge, H - lift) for x in xs] for y in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1): bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
    ring = [(i, 0) for i in range(len(xs))] + [(len(xs) - 1, j) for j in range(1, len(ys))] + [(i, len(ys) - 1) for i in range(len(xs) - 2, -1, -1)] + [(0, j) for j in range(len(ys) - 2, 0, -1)]
    last = [top[j][i] for i, j in ring]
    for inset, z in ((edge * .35, H - lift - edge * .30), (0, H * .52), (.0002, H * .2), (.0010, 0)):
        new = [spot(xs[i], ys[j], inset, z) for i, j in ring]
        for a in range(len(ring)): b = (a + 1) % len(ring); bm.faces.new((last[a], new[a], new[b], last[b]))
        last = new
    for f in bm.faces:
        for l in f.loops: v = l.vert.co; q = min(v.z / H, 1) if v.z < H * .6 else 1; l[u].uv = (.5 + v.x / W * (.994 - .006 * (1 - q)), .5 + v.y / D * (.99 - .01 * (1 - q)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); smooth(o, 75)
    z0 = min(v.co.z for v in me.vertices)
    for v in me.vertices: v.co.z -= z0
    return o


def build(): rug("rug", .90, .50, .009, "rug-black-border", r=.004, lift=.0008, seed=6, edge=.0028)
