"""A black full-size keyboard with blank keys, its back on two low feet."""
from famkit import *


U = 0.01905


def cap(x, y, w, d, z, h, role="plastic-graphite"):
    """A key: straight foot, sides that lean in, a flat top with an eased edge."""
    b, t = 0.0004, 0.0026; L = [((w / 2 - b), (d / 2 - b), 0, 0), (w / 2 - t, d / 2 - t, h - 0.0006, 0.0008), (w / 2 - t - 0.0008, d / 2 - t - 0.0008, h, 0.0008)]; v, f = [], []
    for a, c, q, s in L: v += [(x - a, y - c + s, z + q), (x + a, y - c + s, z + q), (x + a, y + c + s, z + q), (x - a, y + c + s, z + q)]
    for i in (0, 4): f += [(i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k) for k in range(4)]
    return v, f + [(8, 9, 10, 11)]


def build():
    W, D = 0.440, 0.136; tilt = math.radians(5.2); rows = [[1.5] + [1] * 0, None]; V, F_ = [], []; x0 = -W / 2 + 0.0095; y0 = -D / 2 + 0.0125
    main = [[1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25], [2.25] + [1] * 10 + [2.75], [1.75] + [1] * 11 + [2.25], [1.5] + [1] * 12 + [1.5], [1] * 13 + [2]]; Q = []
    for r, ws in enumerate(main):
        x = 0
        for w in ws: Q.append((x + w / 2, r + 0.5, w, 1)); x += w
    y = 5.5 + 0.22
    for x in [0] + [2 + k for k in range(4)] + [6.5 + k for k in range(4)] + [11 + k for k in range(4)]: Q.append((x + 0.5, y, 1, 1))
    n = 15.22; Q += [(n + k + 0.5, y, 1, 1) for k in range(3)] + [(n + k + 0.5, r + 0.5, 1, 1) for k in range(3) for r in (3, 4)] + [(n + k + 0.5, 0.5, 1, 1) for k in range(3)] + [(n + 1.5, 1.5, 1, 1)]
    n = 18.44; Q += [(n + 1, 0.5, 2, 1), (n + 2.5, 0.5, 1, 1), (n + 3.5, 1, 1, 2), (n + 3.5, 3, 1, 2)] + [(n + k + 0.5, r + 0.5, 1, 1) for k in range(3) for r in (1, 2, 3, 4)] + [(n + 3.5, 4.5, 1, 1)]
    k = (W - 0.019) / (22.44 * U); u = U * k; hs = [0.0072, 0.0070, 0.0070, 0.0076, 0.0082, 0.0084]
    for x, y, w, d in Q: v, f = cap(x0 + x * u, y0 + y * U * 0.985, w * u, d * U * 0.985, 0.0092, hs[min(5, int(y))]); m = len(V); V += v; F_ += [tuple(m + i for i in q) for q in f]
    me = bpy.data.meshes.new("keys"); me.from_pydata(V, [], F_); keys = add("keys", me, "plastic-graphite", role="dynamic"); harden(keys, 20); world_uv(keys)
    case = slab("case", rounded([(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)], 0.007, 3), 0, 0.0110, "plastic-black-satin", edge=0.002, steps=2, role="dynamic"); well = box("well", (-W / 2 + 0.007, -D / 2 + 0.010, 0.0108), (W / 2 - 0.007, D / 2 - 0.008, 0.0112), "rubber-black", bevel=0, role="dynamic"); parts = [case, well, keys]
    for o in parts: o.data.transform(Matrix.Translation((0, -D / 2, 0)) @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Translation((0, D / 2, 0)))
    parts += [box("foot", (s * 0.175 - 0.014, D / 2 - 0.018, 0), (s * 0.175 + 0.014, D / 2 - 0.010, 0.0125), "plastic-black-matte", bevel=0.001, role="dynamic") for s in (-1, 1)]; center([fuse("keyboard", parts)])
