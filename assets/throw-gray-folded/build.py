"""Light gray knit throw, folded lengthwise in three, laid over the rolled arm of sofa-gray-2cushion: one end hangs down the outside,
the other rests on the seat. Origin: the middle of the arm at floor level. The seat is on the +X side."""
import math
import numpy as np
from bl.common import *
import cushionkit as soft
from cushionkit import wobble

KNIT, WIDTH, THICK, GAP, R = "knit-gray-light", 0.40, 0.0075, 0.0088, 0.1045
ANGLES = [math.radians(a) for a in range(180, 9, -10)]
PATH = [(-.112, .215), (-.111, .27), (-.110, .33), (-.108, .39), (-.106, .45)] + [(R * math.cos(a), .500 + R * math.sin(a)) for a in ANGLES] + [(.112, .497), (.123, .481), (.143, .4725), (.175, .4715), (.215, .4730), (.250, .4735)]


def line(points, step):
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = (np.array(points[min(max(j, 0), len(points) - 1)]) for j in (i - 1, i, i + 1, i + 2)); k = max(1, round(np.linalg.norm(c - b) / step))
        out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.arange(k) / k]
    return np.array(out + [np.array(points[-1])])


def section():
    """The folded cloth seen from its end: three layers in one S, as (across, away from the arm) points of the middle line."""
    h = WIDTH / 2; r = GAP / 2; mid = [(x, 0) for x in np.linspace(-h + .012, h - r, 34)]
    mid += [(h - r + r * 1.25 * math.sin(a), r - r * math.cos(a)) for a in np.linspace(0, math.pi, 7)[1:-1]] + [(x, GAP) for x in np.linspace(h - r, -h + r, 34)]
    mid += [(-h + r - r * 1.25 * math.sin(a), GAP + r - r * math.cos(a)) for a in np.linspace(0, math.pi, 7)[1:-1]] + [(x, 2 * GAP) for x in np.linspace(-h + r, h - .008, 34)]
    return np.array(mid)


def build():
    path = line(PATH, .011); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; out = np.stack([-t[:, 1], t[:, 0]], 1); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); L = run[-1]
    mid = section(); d = np.gradient(mid, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; side = np.stack([-d[:, 1], d[:, 0]], 1); across = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]); half = THICK / 2
    n = len(mid); cap = lambda i, s: [mid[i] + (d[i] * s * math.cos(a) + side[i] * s * math.sin(a)) * half for a in (-math.pi / 4, 0, math.pi / 4)]
    loop = [mid[i] - side[i] * half for i in range(n)] + cap(n - 1, 1) + [mid[i] + side[i] * half for i in reversed(range(n))] + cap(0, -1); U = list(across) + [across[-1] + .004] * 3 + list(across[::-1] + .11) + [across[0] + .106] * 3; m = len(loop)
    layer = np.array([min(2, max(0, p[1] / GAP)) for p in loop]); verts, faces, uvs = [], [], []; su, sv = material_spec(KNIT)["size_m"]; rows = len(path)
    ends = [(-.0045, .5, .5), (-.0012, .86, .86)] + [(0, 1, 1)] * (rows - 2)
    for k in range(rows):
        s = run[k]; free = max(0, 1 - s / .30); lying = max(0, (s - (L - .16)) / .16); edge = min(1, min(s, L - s) / .006)
        for i, (a, o) in enumerate(loop):
            slide = .012 * (layer[i] - 1) * (1 - s / L * 2) + wobble((a, 0, layer[i] * 3), .16, .004, 4)                       # layers do not end at exactly the same line
            s_ = min(max(s + slide * (1 if 0 < k < rows - 1 else 1), -.02), L + .02); q = np.array([np.interp(s_, run, path[:, c]) for c in (0, 1)]) + (t[0] * min(0, s_) + t[-1] * max(0, s_ - L)); nn = np.array([np.interp(s_, run, out[:, c]) for c in (0, 1)])
            thin = layer.mean(); o_ = (o if edge >= 1 else round(layer[i]) * GAP + (o - round(layer[i]) * GAP) * (.55 + .45 * edge)) + .004 + wobble((a, s, 0), .11, .0085, 1) * (free + .4 * lying) + .010 * free ** 2 * (1 + math.sin(a * 21 + 1)) * .5 + max(0, wobble((a, s, 5), .06, .003, 7)) * layer[i] * .5
            y = a * (1 - .035 * math.exp(-((s - .40) / .13) ** 2) + .02 * free) + wobble((0, s, layer[i]), .14, .006, 9) + .014 * (s / L - .5)
            verts.append((q[0] + nn[0] * o_, y, q[1] + nn[1] * o_))
    for k in range(rows - 1):
        for i in range(m):
            j = (i + 1) % m; faces.append((k * m + i, k * m + j, (k + 1) * m + j, (k + 1) * m + i)); u0, u1 = U[i], U[j]; uvs += [(u0, run[k]), (u1, run[k]), (u1, run[k + 1]), (u0, run[k + 1])]
    for k, flip in ((0, True), (rows - 1, False)):         # the ends: each layer closed by itself, so the fold shows
        for i in range(n - 1):
            f = [k * m + i, k * m + i + 1, k * m + (2 * n + 3 - 1) - (i + 1), k * m + (2 * n + 3 - 1) - i]; f = f[::-1] if flip else f; faces.append(tuple(f)); uvs += [(across[i], 0), (across[i + 1], 0), (across[i + 1], THICK), (across[i], THICK)]
    me = bpy.data.meshes.new("throw"); me.from_pydata(verts, [], faces); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([(a / su, b / sv) for a, b in uvs]).ravel())
    o = add("throw", me, KNIT); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); soft.shade(o)
    soft.reduce(o, 5800, hide=None)
