"""A small dense rug: overlapping circles and blocks in blue, navy, cream, and taupe. One picture covers it."""
from famkit import *


def build():
    W, D = 0.95, 0.50; nx, ny = 56, 30; R = 0.022; prof = lambda e: 0.0112 * (1 - (1 - min(1.0, e / 0.0075)) ** 2.2) ** 0.5 + 0.0006; q = lambda t, n: (t + 0.0) if 0 < t < n else t
    spread = lambda n, L: [L * x for x in [-0.5, -0.5 + 0.0012 / L, -0.5 + 0.0035 / L, -0.5 + 0.0075 / L] + list(np.linspace(-0.5 + 0.016 / L, 0.5 - 0.016 / L, n)) + [0.5 - 0.0075 / L, 0.5 - 0.0035 / L, 0.5 - 0.0012 / L, 0.5]]; X, Y = spread(nx, W), spread(ny, D); bm = bmesh.new(); L = bm.loops.layers.uv.new("UVMap"); V = []
    for x in X:
        c = []
        for y in Y:
            ax, ay = W / 2 - abs(x), D / 2 - abs(y); e = min(ax, ay); px, py = x, y
            if ax < R and ay < R:                               # round corners: pull the square corner in along its diagonal
                a, b = 1 - ax / R, 1 - ay / R; f = math.sqrt(1 - b * b / 2), math.sqrt(1 - a * a / 2); px, py = math.copysign(W / 2 - R + R * a * f[0], x), math.copysign(D / 2 - R + R * b * f[1], y)
            h = prof(e) + (0.0007 * noise.noise(Vector((x * 9, y * 9, 2.0))) + 0.0004 * noise.noise(Vector((x * 40, y * 40, 5.0)))) * min(1, e / 0.02); c.append(bm.verts.new((px, py, max(0.0, h - 0.0006) if e < 1e-6 else h)))
        V.append(c)
    for i in range(len(X) - 1):
        for j in range(len(Y) - 1):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
            for l in f.loops: l[L].uv = (l.vert.co.x / W * 0.996 + 0.5, l.vert.co.y / D * 0.996 + 0.5)
    me = bpy.data.meshes.new("rug"); bm.to_mesh(me); bm.free(); smooth(add("rug", me, "rug-blue-circles"), 80)
