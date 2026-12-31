"""A 1.8 m wide shower curtain on rings, with a ribbed cloth liner and a clear one behind it, open and drawn closed, see bl/covers.py. It hangs in folds of the right length: the cloth is never stretched.
Everything follows the bow of the rod. The cloth hangs outside the tub, the liners lean over its rim and hang inside."""
from bathkit import *
from bl.covers import Two
CLOTH, H = 1.80, 1.93
MIDDLE, ROD = 0.507, 1.48                                   # where the middle of the rod is, from the middle of the open curtain, and how long the rod is
rod_y = lambda x: 0.012 - 0.030 * (1 - (2 * (x - MIDDLE) / ROD) ** 2)      # as in shower-rod-nickel-curved, seen from here


def plan(long, width, folds, z, ph, cols, push=0.0):
    """Seen from above: a line of a certain length that meanders so much that it only gets `width` far. Returns (x, y) for each column, y around 0."""
    s = np.linspace(0, 1, cols + 1); u = s + 0.020 * np.sin(2 * np.pi * s * 1.3 + ph[0]) + 0.012 * np.sin(2 * np.pi * s * 2.7 + ph[1]); phase = 2 * np.pi * folds * (u - u[0]) / (u[-1] - u[0]); bend = 1 + 0.10 * np.sin(phase * 0.5 + ph[2]) + 0.05 * np.sin(phase * 0.31 + ph[3] + z * 1.2); lo, hi = 0.0, 2.6
    for _ in range(30):                                     # how strongly it must meander to end at the right width
        k = (lo + hi) / 2; a = k * bend * np.cos(phase + push * np.sin(phase * 0.5 + ph[4])); x = np.concatenate([[0], np.cumsum(np.cos((a[1:] + a[:-1]) / 2))]) * long / cols
        if x[-1] > width: lo = k
        else: hi = k
    y = np.concatenate([[0], np.cumsum(np.sin((a[1:] + a[:-1]) / 2))]) * long / cols; t = np.linspace(0, 1, cols + 1); y = y - (y[-1] - y[0]) * t; return x - width / 2, y - (y.max() + y.min()) / 2


def hang(long, ends, folds, zs, seed, cols, y_of):
    """One pose, [row from the bottom][column]. ends(z): from where to where it reaches along the rod. y_of(z, half): the middle of its folds, half as deep as they are, from the rod."""
    ph = np.random.default_rng(seed).uniform(0, 6.28, 12); rows = []; i = np.arange(cols + 1)
    for z in zs:
        d = (H - z) / H; a, b = ends(z); x, y = plan(long, b - a, folds, d * 0.8, ph, cols, push=0.25 * d); soft = 0.35 + 0.65 * min(1, d / 0.12); half = np.abs(y).max() * soft; x = x + (a + b) / 2
        wave = np.array([0.003 * noise.noise(Vector((k * 0.22, d * 7, ph[7]))) for k in i]); up = np.array([0.0035 * noise.noise(Vector((k * 0.12, ph[8], z > 1))) for k in i]) - (0.004 * np.abs(np.sin(i * np.pi * 12 / cols)) if z > H - 0.001 else 0)
        rows.append(np.stack([x + 0.004 * np.sin(d * 5 + ph[6] + i * 0.1) * min(1, d * 4), y * soft + rod_y(x) * (1 if z > 0.35 or y_of is outside else max(0, z / 0.35)) + y_of(z, half) + wave, z + up], 1))
    return np.array(rows)


def outside(z, half): return -(half + 0.008) * min(1, max(0, (H - 0.02 - z) / 0.45))
def inside(z, half, gap=0.0):
    """Just behind the cloth at the top, past the rim of the tub at 0.27, and down along its wall."""
    return gap + half + float(np.interp(z, [0.0, 0.045, 0.18, 0.30, H], [0.145, 0.142, 0.121, 0.106, 0.004]))


def rings(at, rod, metal):
    """Thin wire rings that ride on the rod and carry the cloth. at: for both poses where they hold it."""
    R = Two(); g = np.linspace(0, 2 * np.pi, 18)
    for i in range(len(at[0])):
        tilt = 1 if i % 2 else -1; pts = []
        for x, y in (p[i] for p in at): c = rod_y(x); low = ((1 - np.sin(g)) / 2) ** 2; pts.append(np.stack([x + tilt * np.cos(g) * 0.010, c + 0.0185 * np.cos(g) + (y - c) * low, rod - 0.0185 + 0.0325 * np.sin(g)], 1))
        R.tube(*pts, 0.0015, 6)
    R.done("rings", metal, meters=True)


def curtain():
    zs = [0.0, 0.012, 0.10, 0.22, 0.36, 0.52, 0.70, 0.88, 1.06, 1.24, 1.40, 1.55, 1.66, 1.70, 1.760, 1.766, 1.82, 1.88, H]; mats = ["fabric-ogee-blue", "fabric-canvas-white", "fabric-thread-slate"]; cols, folds = 156, 11
    both = lambda long, open_, shut, folds, zs, seed, cols, y_of: [hang(long, e, folds, zs, seed, cols, y_of) for e in (open_, shut)]
    grid = lambda long, cols, zs, m: np.stack(np.meshgrid(np.linspace(0, long, cols + 1) / material_spec(m)["size_m"][0], np.array(zs) / material_spec(m)["size_m"][1]), -1)
    A, B = both(CLOTH, lambda z: (-0.228, 0.232), lambda z: (-0.215, 1.225), folds, zs, 3, cols, outside); C = Two(); C.cloth(A, B, grid(CLOTH, cols, zs, mats[0]), 0.0009); o = C.done("cloth", mats[0]); lay = o.data.uv_layers[0].data; s0 = material_spec(mats[0])["size_m"]
    for m in mats[1:]: o.data.materials.append(material(m))
    for p in o.data.polygons:                              # a white band with a thin line at the top, whose materials repeat at another size
        z = sum(lay[i].uv.y for i in p.loop_indices) / len(p.loop_indices) * s0[1]; p.material_index = 0 if z < 1.6999 else 2 if 1.7601 < z < 1.7659 else 1
        if p.material_index:
            s = material_spec(mats[p.material_index]).get("size_m", [1, 1])
            for i in p.loop_indices: u = lay[i].uv; lay[i].uv = (u.x * s0[0] / s[0], u.y * s0[1] / s[1])
    # The liners are shorter, or their folds would not fit between the cloth and the rim. At the ends of the tub they draw together, because its corners are round.
    low = lambda z: min(1, max(0, (1.70 - z) / 1.40)); a = lambda z: (-0.215 + 0.115 * low(z), 0.235 + 0.035 * low(z)); b = lambda z: (-0.205 + 0.115 * low(z), 1.215 - 0.105 * low(z)); L = "fabric-shower-liner"
    zl = [0.045, 0.057, 0.18, 0.30, 0.42, 0.70, 1.0, 1.3, 1.6, 1.8, H - 0.012]; P = both(1.55, a, b, 12, zl, 4, 96, inside); C = Two(); C.cloth(*P, grid(1.55, 96, zl, L), 0.0009); C.done("liner", L)
    zc = [0.055, 0.18, 0.30, 0.42, 0.70, 0.95, 1.2, 1.45, 1.7, H - 0.016]; deep = [np.interp(zc, zl, np.ptp(q[..., 1], 1)) for q in P]; Q = [hang(1.50, e, 13, zc, 5, 91, lambda z, half, k=k: inside(z, half, float(np.interp(z, zc, deep[k])) * 0.85 + 0.003)) for k, e in enumerate((a, b))]
    C = Two(); C.grid(*Q, grid(1.50, 91, zc, L)); C.done("clear", "glass-clear", role="glass")
    n = 12; at = [round(cols * (i + 0.12) / (n - 0.76)) for i in range(n)]; rings([[p[-1][j][:2] for j in at] for p in (A, B)], H + 0.040, "metal-nickel-polished")
