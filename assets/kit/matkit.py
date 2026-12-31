"""A thick soft bath mat: rounded edge, a stitched groove, and a pile that is not quite even."""
from bathkit import *


def mat(W, D, m, seam, seed=1, high=0.017, groove=0.004, corner=0.022):
    nx, ny = 62, 42; xs = np.linspace(-W / 2, W / 2, nx + 1); ys = np.linspace(-D / 2, D / 2, ny + 1); bm = bmesh.new(); L = bm.loops.layers.uv.new("UVMap"); V = {}
    def warpgrid(a, half, s):                              # moves two grid lines into the seam
        out = np.array(a)
        for t in (-(half - s) - 0.004, -(half - s), -(half - s) + 0.004, (half - s) - 0.004, half - s, (half - s) + 0.004, -half + 0.004, half - 0.004, -half + 0.012, half - 0.012): out[np.argsort(np.abs(out - t))[0]] = t
        return np.sort(out)
    xs, ys = warpgrid(xs, W / 2, seam), warpgrid(ys, D / 2, seam)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            e = min(W / 2 - abs(x), D / 2 - abs(y)); z = high * (1 - max(0, 1 - e / 0.012) ** 2.2) * 0.93 + 0.0009 * noise.noise(Vector((x * 14, y * 14, seed))) + 0.0007 * noise.noise(Vector((x * 45, y * 45, seed))); z -= groove * math.exp(-((e - seam) / 0.0035) ** 2) if seam else 0
            cx, cy = W / 2 - corner, D / 2 - corner; px, py = x, y
            if abs(x) > cx and abs(y) > cy: dx, dy = (abs(x) - cx) / corner, (abs(y) - cy) / corner; k = max(dx, dy) / max(math.hypot(dx, dy), 1e-9); px, py = math.copysign(cx + dx * k * corner, x), math.copysign(cy + dy * k * corner, y)
            V[i, j] = (bm.verts.new((px + (0.0012 * noise.noise(Vector((y * 9, seed, 1))) if e < 0.001 else 0), py + (0.0012 * noise.noise(Vector((x * 9, seed, 2))) if e < 0.001 else 0), max(z, 0.0045 if e < 1e-6 else z))), ((x + W / 2) / W, (y + D / 2) / D))
    def face(q):
        f = bm.faces.new([v for v, _ in q])
        for l, (_, t) in zip(f.loops, q): l[L].uv = t
    for i in range(nx):
        for j in range(ny): face([V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]])
    rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]; low = [(bm.verts.new((V[k][0].co.x * 0.997, V[k][0].co.y * 0.997, 0)), V[k][1]) for k in rim]
    for a in range(len(rim)): b = (a + 1) % len(rim); face([low[a], low[b], V[rim[b]], V[rim[a]]])
    me = bpy.data.meshes.new("mat"); bm.to_mesh(me); bm.free(); o = add("mat", me, m); smooth(o, 80); return o
