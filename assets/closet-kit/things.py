"""Everything in the closets that does not hang from a hanger: shelves and rods, folded cloth, shoes, bags, boxes, baskets."""
import sys
from closetkit import *
from closetkit import P1, P2, P3

TRIM, CHROME = "paint-trim-white", "metal-chrome-polished"
OUT, SHELF, ROD, FROM = 0.305, 1.745, 1.645, 0.285         # depth and top of the shelf, top of the rod, and how far the rod is from the back wall


# ---------------------------------------------------------------- shelves and rods

def rod_shelf(w):
    """Shelf on cleats with a chrome rod under it. Origin: on the back wall, in the middle, at floor height."""
    a = w / 2; t = 0.018; z = SHELF - t; B = [box("shelf", (-a, -OUT, z), (a, 0, SHELF), TRIM, bevel=0.0018), box("cleat", (-a, -0.018, z - 0.064), (a, 0, z), TRIM, bevel=0.0012)]
    for s in (-1, 1):
        B.append(box("cleat", (s * a, -0.340, z - 0.089), (s * (a - 0.018), -0.018, z), TRIM, bevel=0.0012)); c = z - 0.089 / 2 - 0.02
        q = lathe("cup", [(0.0300, 0.0), (0.0300, 0.0025), (0.0270, 0.0040), (0.0215, 0.0045), (0.0205, 0.0150), (0.0172, 0.0150), (0.0172, 0.003)], CHROME, segments=28); put(q, (s * (a - 0.018), -FROM, ROD - 0.016), (0, -90 * s, 0)); B.append(q)
        for y, dz in ((-0.07, 0), (-0.21, 0)): q = lathe("screw", [(0, 0.0010), (0.0030, 0.0010), (0.0040, 0.0004), (0.0042, 0)], TRIM, segments=10); put(q, (s * (a - 0.018), y, z - 0.045), (0, -90 * s, 0)); B.append(q)
    q = lathe("rod", [(0.016, -a + 0.020), (0.016, 0), (0.016, a - 0.020)], CHROME, segments=28); put(q, (0, -FROM, ROD - 0.016), (0, 90, 0)); B.append(q); return together("closet-rod-shelf", B)


def shelves(w, d, heights, name="shelves", lip=0.0):
    """Plain white shelves on cleats, wall to wall."""
    a = w / 2; B = []
    for z in heights:
        B.append(box("shelf", (-a, -d, z - 0.018), (a, 0, z), TRIM, bevel=0.0018)); B.append(box("cleat", (-a, -0.018, z - 0.056), (a, 0, z - 0.018), TRIM, bevel=0.0012))
        if lip: B.append(box("nose", (-a, -d - 0.012, z - 0.036), (a, -d, z + 0.0004), TRIM, bevel=0.0020))
        for s in (-1, 1): B.append(box("cleat", (s * a, -d + 0.03, z - 0.056), (s * (a - 0.018), -0.018, z - 0.018), TRIM, bevel=0.0012))
    return together(name, B)


# ---------------------------------------------------------------- folded cloth

def fold(w, d, t, mat, z0=0.0, seed=1, double=False, soft=1.0, at=(0, 0), turn=0.0, press=0.0, cells=0.031, hem=None):
    """A folded piece lying down. The round fold faces the front. t: thickness of one layer. double: folded twice. Returns the parts and its height."""
    parts = []; H = (4 if double else 2) * t * 1.04
    def top(x, y, k): return (bump((x, y, seed * 3.7), 0.16, 0.0070 * soft, seed) + bump((x, y, seed + 9), 0.06, 0.0022 * soft, seed)) * k - 0.0045 * soft * k * (max(0, abs(x) / (w / 2) - 0.72) / 0.28) ** 2
    for layer in ((0, 1) if double else (0,)):
        r = (1.5 - layer) * t if double else t * 0.5; mid = (2 * t if double else t) * 1.02; hw = w / 2 - layer * 0.003; back = d / 2 - 0.004 * layer; front = -d / 2 + r + t / 2 + (0.002 if layer else 0); n = max(4, round((back - front) / cells)); L = [(back - (back - front) * i / n, mid - r) for i in range(n + 1)]; L += [(front - r * math.cos(a) * (1.10 if double else 1.25), mid - r * math.sin(a) * -1) for a in (math.radians(q) for q in ((-58, -28, 0, 28, 58) if not layer else (-45, 0, 45)))]; L += [(front + (back - front) * i / n, mid + r) for i in range(n + 1)]
        L = np.array(L); D = np.gradient(L, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; N = np.stack([-D[:, 1], D[:, 0]], 1); h = t * 0.485; m = len(L); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]); cols = max(6, round(w / cells)); xs = [-hw, -hw + 0.0016, -hw + 0.005] + [-hw + 0.005 + (2 * hw - 0.010) * i / cols for i in range(1, cols)] + [hw - 0.005, hw - 0.0016, hw]; thin = [0.45, 0.85, 1] + [1] * (cols - 1) + [1, 0.85, 0.45]
        V_, F, U = [], [], []
        for x, k in zip(xs, thin):
            ring = [L[i] + N[i] * h * k for i in range(m)] + [L[i] - N[i] * h * k for i in reversed(range(m))]
            for j, (y, z) in enumerate(ring): q = z / H; yy = y + bump((x, z * 3, seed + layer), 0.10, 0.0040 * soft, 5) + bump((x, seed, layer), 0.30, 0.004 * soft, 6); V_.append((x + bump((y * 1.5, z * 25, seed), 0.12, 0.0030 * soft, 8) * (abs(x) / hw), yy, z + max(-0.3 * z, top(x, y, q)) - press * q * max(0, -y / d * 2)))
        S = 2 * m; Us = list(arc) + list(arc[::-1])
        for a in range(len(xs) - 1):
            for j in range(S):
                k = (j + 1) % S; F.append((a * S + j, a * S + k, (a + 1) * S + k, (a + 1) * S + j)); U += [(xs[a] + 0.3 * seed, Us[j]), (xs[a] + 0.3 * seed, Us[k] if k else Us[j]), (xs[a + 1] + 0.3 * seed, Us[k] if k else Us[j]), (xs[a + 1] + 0.3 * seed, Us[j])]
        for a, flip in ((0, 0), (len(xs) - 1, 1)):
            for i in range(m - 1): q = [a * S + i, a * S + i + 1, a * S + S - 2 - i, a * S + S - 1 - i]; F.append(tuple(q[::-1] if flip else q)); U += [(arc[i], 0), (arc[i + 1], 0), (arc[i + 1], t), (arc[i], t)]
        o = mesh("fold", V_, F, mat, U, "shell", 80); outward(o); put(o, (at[0], at[1], z0), (0, 0, turn)); parts.append(o)
    return parts, H


def pile(items, name, seed=3, cells=0.031):
    """items: (width, depth, layer thickness, material, folded twice). From the bottom up. cells: how far apart the points of the cloth are."""
    r = random.Random(seed); z = 0.0; P = []
    for k, (w, d, t, mat, twice) in enumerate(items): q, h = fold(w * r.uniform(0.985, 1.01), d * r.uniform(0.985, 1.01), t, mat, z, seed * 10 + k, twice, at=(r.uniform(-0.005, 0.005), r.uniform(-0.004, 0.004)), turn=r.uniform(-1.8, 1.8), cells=cells); P += q; z += h * 0.985
    return together(name, P)


# ---------------------------------------------------------------- shoes

def sole_line(L, W, toe=0.5, n=60, waist=0.80, inner=1):
    """Outline of a right shoe seen from above, from the toe around the outer side (+X) to the heel and back. The toe points to -Y."""
    a = W / 2; y = lambda t: -L / 2 + L * t; k = toe
    out = [(-0.10 * a, y(0)), (0.35 * a * k * 1.6, y(0.018)), (0.74 * a, y(0.10)), (0.98 * a, y(0.24)), (1.0 * a, y(0.36)), (0.88 * a * (0.5 + waist / 2), y(0.55)), (0.80 * a * (0.5 + waist / 2), y(0.72)), (0.76 * a, y(0.88)), (0.50 * a, y(0.975)), (0.0, y(1.0)), (-0.50 * a, y(0.975)), (-0.72 * a, y(0.88)), (-0.66 * a * waist * 1.05, y(0.70)), (-0.70 * a * waist * 1.12, y(0.55)), (-0.98 * a, y(0.34)), (-0.96 * a, y(0.20)), (-0.74 * a, y(0.07)), (-0.46 * a, y(0.012))]
    c = curve(out, 0.0015, True); c = np.vstack([c, c[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); q = np.linspace(0, s[-1], n, endpoint=False); return np.stack([np.interp(q, s, c[:, i]) for i in (0, 1)], 1)


def around(points, n, start=None):
    """n points along a closed line of (x, y, z)."""
    c = curve(points, 0.0015, True); c = np.vstack([c, c[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); q = np.linspace(0, s[-1], n, endpoint=False); return np.stack([np.interp(q, s, c[:, i]) for i in range(3)], 1)


def shoe(L, W, opening, upper, sole, lining, sole_h=(0.022, 0.026), lip=0.004, heel=0.0, full=1.0, toe=0.5, waist=0.8, n=44, rows=9, spring=0.012, parts_=None, padded=0.003, deep=0.012, toebox=0.032):
    """One right shoe. opening: closed line around the top, from the front of the throat around the outer side to the heel and back.
    upper: a material, or a function (along 0 toe to 1 heel, up 0 to 1, x) that gives one."""
    S = sole_line(L, W, toe, n, waist); T = around(opening, n); lift = lambda y: spring * max(0, (-y / (L / 2) - 0.35) / 0.65) ** 2 + heel * min(1, max(0, (y / (L / 2) + 0.15) / 0.75)); hs = lambda y: sole_h[0] + (sole_h[1] - sole_h[0]) * (y / L + 0.5); P = []
    c = np.array((0, 0.0)); sc = lambda k: np.stack([S[:, 0] * k, S[:, 1] * (1 - (1 - k) * W / L)], 1)
    base = [V((x, y, lift(y) + hs(y))) for x, y in sc(1 - 0.0025 / (W / 2))]
    # sole: straight sides with rounded edges
    rings = [[V((x, y, lift(y) * 1.0 + z(y))) for x, y in sc(1 + g / (W / 2))] for g, z in ((lip - 0.012, lambda y: 0.0002), (lip - 0.003, lambda y: 0.0), (lip - 0.0004, lambda y: 0.0022), (lip, lambda y: hs(y) * 0.5), (lip - 0.0004, lambda y: hs(y) - 0.0015), (lip - 0.0030, lambda y: hs(y) + 0.0006), (-0.006, lambda y: hs(y) + 0.0006))]
    o = loft(rings, sole, "sole", caps=True, angle=45); outward(o); P.append(o)
    if heel:                                               # a stacked heel under the back
        idx = [i for i in range(n) if S[i, 1] > L * 0.20]; idx = idx if idx[-1] - idx[0] == len(idx) - 1 else idx; front = L * 0.20; Q = [(S[i, 0] * 0.99, S[i, 1]) for i in idx]; rr = [[V((x * k, y, z)) for x, y in Q] for k, z in ((0.93, 0.0), (0.95, 0.0015), (0.985, lift(L * 0.35) + 0.002))]; o = loft(rr, sole, "heel", angle=45); outward(o); P.append(o)
    # upper
    U = []; f = lambda t: 1 - (1 - t) ** 1.0
    for r in range(rows + 1):
        t = r / rows; ring = []
        for i in range(n):
            s, e = np.array(base[i]), T[i]; away = np.linalg.norm(e[:2] - s[:2]); dome = min(1, away / 0.045); rise = max(e[2] - s[2], 0.004); front = min(1, max(0, (-S[i, 1] / (L / 2) - 0.30) / 0.45)); front = front * front * (3 - 2 * front)
            ha = (1 - front) * 0.80 + front * min(0.95, toebox / rise); s0 = (1 - front) * 0.75 + front * min(0.6, 0.034 / max(away, 0.02)); xs_ = t ** (1 + 0.9 * dome); q = min(1, xs_ / s0); zt = (1 - dome) * t + dome * (ha * math.sqrt(1 - (1 - q) ** 2) + (1 - ha) * (xs_ ** 1.45 if front > 0.5 else xs_ ** 1.2)); xt = (1 - dome) * t + dome * xs_
            p = s + (e - s) * np.array((xt, xt, zt)); out_ = np.array((S[i, 0] / (W / 2), S[i, 1] / (L / 2) * 0.4)); belly = math.sin(math.pi * t) * 0.0045 * full * (1 - dome * 0.6); p[:2] += out_ * belly; ring.append(V(p))
        U.append(ring)
    TT = [V(p) for p in T]; ce = sum(TT, V()) / n; inn = [V((ce.x - p.x, (ce.y - p.y) * 0.35, 0)).normalized() for p in TT]
    U += [[p + V((0, 0, 0.0016)) + q * 0.0010 for p, q in zip(TT, inn)], [p + V((0, 0, 0.0012)) + q * (0.0022 + padded) for p, q in zip(TT, inn)]]
    fn = upper if callable(upper) else (lambda a, u, x: upper); names = []; verts = [p for r in U for p in r]; F, UV, idxs = [], [], []; arc = [0.0]
    for i in range(n): arc.append(arc[-1] + (U[0][(i + 1) % n] - U[0][i]).length)
    vv = [0.0]
    for a, b in zip(U, U[1:]): vv.append(vv[-1] + max((p - q).length for p, q in zip(a, b)) * 0.8)
    for r in range(len(U) - 1):
        for i in range(n):
            j = (i + 1) % n; F.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i)); UV += [(arc[i], vv[r]), (arc[i + 1], vv[r]), (arc[i + 1], vv[r + 1]), (arc[i], vv[r + 1])]; m = fn((S[i, 1] / L + 0.5), min(1, (r + 0.5) / rows), S[i, 0] / (W / 2)); 
            if m not in names: names.append(m)
            idxs.append(names.index(m))
    me = bpy.data.meshes.new("upper"); me.from_pydata([tuple(v) for v in verts], [], F); o = add("upper", me, names, role="dynamic"); me.polygons.foreach_set("material_index", idxs); lay = me.uv_layers.new(name="UVMap"); sz = [material_spec(m).get("size_m", [1, 1]) for m in names]; lay.data.foreach_set("uv", np.array([(u / sz[idxs[k // 4]][0], v / sz[idxs[k // 4]][1]) for k, (u, v) in enumerate(UV)]).ravel()); outward_shoe(o, ce); smooth(o, 75); P.append(o)
    # inside: down to the insole
    I0 = [p + V((0, 0, 0.0012)) + q * (0.0022 + padded) for p, q in zip(TT, inn)]; ins = [V((x * 0.80, y * 0.90 + 0.004, lift(y) + hs(y) + deep * 0.4)) for x, y in S]; I1 = [p.lerp(q, 0.30) - V((0, 0, 0.004)) for p, q in zip(I0, ins)]; I2 = [p.lerp(q, 0.75) for p, q in zip(I0, ins)]; o = loft([I0, I1, I2, ins], lining, "lining", caps=False, angle=80); s = sum(p.normal.dot(ce - p.center) * p.area for p in o.data.polygons if p.center.z > ins[n // 2].z + 0.004)
    if s < 0: o.data.flip_normals()
    P.append(o); q = mesh("insole", ins, [tuple(range(n))], lining, [(p.x, p.y) for p in ins]); 
    if q.data.polygons[0].normal.z < 0: q.data.flip_normals()
    P.append(q); return P, dict(U=U, T=TT, S=S, lift=lift, n=n)


def outward_shoe(o, ce):
    s = sum(p.normal.dot(V((p.center.x, p.center.y * 0.2, 0.01))) * p.area for p in o.data.polygons)
    if s < 0: o.data.flip_normals()


def mirrored(objs):
    out = []
    for o in objs:
        me = o.data.copy(); q = bpy.data.objects.new(o.name + "-l", me); bpy.context.scene.collection.objects.link(q); q["role"] = "dynamic"; me.transform(Matrix.Diagonal((-1, 1, 1, 1))); me.flip_normals(); out.append(q)
    return out


def pair(name, P, gap, yaw=3, back=0.012):
    Q = mirrored(P); [put(o, (gap / 2, 0, 0), (0, 0, yaw)) for o in P]; [put(o, (-gap / 2, back, 0), (0, 0, -yaw * 0.6)) for o in Q]; o = together(name, P + Q, "dynamic"); return center(o)


def center(o):
    a = np.array([v.co for v in o.data.vertices]); lo, hi = a.min(0), a.max(0); o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); o.data.update(); return o


def laces(T, front, back, count_, mat, r=0.0016, rise=0.0030, bow=True, y_of=None):
    """Bars across the throat between its two edges, crossing, and a bow at the top."""
    P = []; R = sorted([p for p in T if p.x > 0], key=lambda p: p.y); L_ = sorted([p for p in T if p.x <= 0], key=lambda p: p.y)
    def edge(side, y): S = R if side > 0 else L_; q = min(S, key=lambda p: abs(p.y - y) + (0.02 if abs(p.x) < 0.004 else 0)); return q + V((side * 0.0045, 0, -0.0004))
    ys = [front + (back - front) * k / (count_ - 1) for k in range(count_)]
    for k, y in enumerate(ys):
        a, b = edge(1, y), edge(-1, y if k == 0 else ys[k - 1]); c, d = edge(-1, y), edge(1, y if k == 0 else ys[k - 1])
        for p, q, e in ((a, b, 0), (c, d, 0.0024)) if k else ((a, b, 0),): m = (p + q) / 2 + V((0, 0, rise + e + 0.002)); P.append(pipe([p + V((0, 0, -0.001)), p.lerp(m, 0.35) + V((0, 0, rise * 0.8)), m, q.lerp(m, 0.35) + V((0, 0, rise * 0.8)), q + V((0, 0, -0.001))], r, mat, 5))
    if bow:
        c = (edge(1, back) + edge(-1, back)) / 2 + V((0, 0.002, rise + 0.007))
        for s in (-1, 1): P.append(pipe(curve([c, c + V((s * 0.016, 0.004, 0.006)), c + V((s * 0.034, -0.004, -0.003)), c + V((s * 0.030, -0.014, -0.008)), c + V((s * 0.012, -0.006, 0.000)), c], 0.006), r * 0.95, mat, 5)); P.append(pipe(curve([c, c + V((s * 0.010, -0.012, 0.002)), c + V((s * 0.022, -0.030, -0.009)), c + V((s * 0.026, -0.044, -0.020))], 0.008), r * 0.95, mat, 5))
        P.append(pipe([c + V((-0.005, 0, 0)), c + V((0, 0.0005, 0.0015)), c + V((0.005, 0, 0))], r * 1.7, mat, 6))
    return P


def tongue(line, wide, mat, thick=0.004):
    L = curve(line, 0.010); rows = []
    for k, p in enumerate(L):
        t = k / (len(L) - 1); w = wide * (0.72 + 0.28 * t) / 2 * (1 if k < len(L) - 1 else 0.86); d = L[min(k + 1, len(L) - 1)] - L[max(k - 1, 0)]; nn = V((0, -d[2], d[1])).normalized(); nn = nn if nn.z > 0 or nn.y < 0 else -nn; q = V(p); rows.append([q + V((x * w, 0, 0)) + nn * (thick * z - 0.0035 * x * x) for x, z in ((-1, 0), (-0.96, 0.8), (-0.5, 1), (0, 1.05), (0.5, 1), (0.96, 0.8), (1, 0), (0.5, -0.1), (-0.5, -0.1))])
    return outward(loft(rows, mat, "tongue", angle=70))


def sneakers(name, L=0.292, W=0.100, main="fabric-woven-charcoal", trim="leather-white-shoe", sole="plastic-white", lace="jersey-white", k=1.0, straps=False):
    y = lambda t: -L / 2 + L * t; h = k; O = [(0, y(0.335), 0.066 * h), (0.017 * h, y(0.36), 0.069 * h), (0.022 * h, y(0.46), 0.079 * h), (0.026 * h, y(0.56), 0.087 * h), (0.034 * h, y(0.66), 0.083 * h), (0.033 * h, y(0.82), 0.076 * h), (0.022 * h, y(0.945), 0.086 * h), (0, y(0.975), 0.093 * h), (-0.022 * h, y(0.945), 0.086 * h), (-0.033 * h, y(0.82), 0.079 * h), (-0.034 * h, y(0.66), 0.086 * h), (-0.026 * h, y(0.56), 0.087 * h), (-0.022 * h, y(0.46), 0.079 * h), (-0.017 * h, y(0.36), 0.069 * h)]
    def up(a, u, x): return trim if a > 0.88 and u > 0.12 else trim if u < 0.12 else main
    P, I = shoe(L, W, O, up, sole, "fleece-heather", sole_h=(0.019 * h, 0.028 * h), lip=0.003, spring=0.011, padded=0.005, n=60, rows=8, toebox=0.028 * h)
    P.append(tongue([(0, y(0.33), 0.062 * h), (0, y(0.42), 0.071 * h), (0, y(0.52), 0.082 * h), (0, y(0.60), 0.098 * h), (0, y(0.625), 0.106 * h)], 0.050 * h, main))
    if straps:
        for t, w in ((0.43, 0.020), (0.545, 0.020)):       # hook and loop straps over the throat
            zc = 0.087 * h + (t - 0.43) * 0.13; Q = [V((x * h, y(t) + abs(x) * 0.10, zc - z)) for x, z in ((-0.040, 0.0215), (-0.034, 0.0105), (-0.022, 0.0025), (0, 0), (0.022, 0.0025), (0.034, 0.0105), (0.040, 0.0215))]; Q = [V(q) for q in curve(Q, 0.008)]; rows = []
            for i, q in enumerate(Q): d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); nn = V((-d.z, 0, d.x)); nn = nn if nn.z > 0 or abs(nn.z) < 1e-3 else -nn; rows.append([q + V((0, a * w / 2, 0)) + nn * b for a, b in ((-1, 0), (-0.94, 0.0024), (0.94, 0.0024), (1, 0))])
            P.append(outward(loft(rows, trim, "strap", angle=50)))
    else: P += laces(I["T"], y(0.375), y(0.565), 5, lace)
    P.append(pipe(curve([(0, y(0.968), 0.080 * h), (0, y(1.0), 0.090 * h), (0, y(1.004), 0.102 * h), (0, y(0.985), 0.103 * h), (0, y(0.962), 0.094 * h)], 0.006), 0.0032, trim, 6, flat=0.5, up=(0, 1, 0))); return pair(name, P, W + 0.018, 3)


def boots(name):
    L, W = 0.300, 0.101; y = lambda t: -L / 2 + L * t; M = "leather-brown-shoe"
    O = [(0, y(0.42), 0.104), (0.016, y(0.435), 0.110), (0.023, y(0.49), 0.134), (0.032, y(0.55), 0.158), (0.042, y(0.66), 0.166), (0.041, y(0.82), 0.166), (0.026, y(0.93), 0.168), (0, y(0.955), 0.170), (-0.026, y(0.93), 0.168), (-0.041, y(0.82), 0.166), (-0.042, y(0.66), 0.166), (-0.032, y(0.55), 0.158), (-0.023, y(0.49), 0.134), (-0.016, y(0.435), 0.110)]
    P, I = shoe(L, W, O, M, "rubber-black", "suede-beige", sole_h=(0.014, 0.016), lip=0.005, heel=0.020, spring=0.012, padded=0.004, n=48, rows=11, toebox=0.036)
    P.append(tongue([(0, y(0.40), 0.092), (0, y(0.44), 0.110), (0, y(0.50), 0.137), (0, y(0.555), 0.162), (0, y(0.575), 0.176)], 0.058, M)); P += laces(I["T"], y(0.445), y(0.55), 5, "fabric-speaker-black", r=0.0017, rise=0.0035)
    S = [V((x * 1.075, yy * 1.02, I["lift"](yy) + 0.0165 + 0.002 * (yy / L + 0.5))) for x, yy in I["S"]]; P.append(outward(loft([[p + V((0, 0, 0)) for p in S], [p * 1.0 + V((0, 0, 0.0030)) for p in S], [V((p.x * 0.93, p.y * 0.975, p.z + 0.0034)) for p in S]], "suede-beige", "welt", caps=False)))
    P.append(pipe(curve([(0, y(0.948), 0.150), (0, y(0.985), 0.166), (0, y(0.985), 0.184), (0, y(0.955), 0.186), (0, y(0.935), 0.168)], 0.008), 0.0055, M, 6, flat=0.35, up=(0, 1, 0))); return pair(name, P, W + 0.022, 4)


def loafers(name):
    L, W = 0.288, 0.094; y = lambda t: -L / 2 + L * t; M = "leather-black"
    O = [(0, y(0.345), 0.059), (0.019, y(0.362), 0.0585), (0.031, y(0.445), 0.058), (0.036, y(0.60), 0.056), (0.035, y(0.74), 0.057), (0.031, y(0.88), 0.064), (0.018, y(0.955), 0.072), (0, y(0.97), 0.075), (-0.018, y(0.955), 0.072), (-0.031, y(0.88), 0.064), (-0.035, y(0.74), 0.058), (-0.036, y(0.60), 0.058), (-0.031, y(0.445), 0.059), (-0.019, y(0.362), 0.0585)]
    P, I = shoe(L, W, O, M, "rubber-black", "leather-band-tan", sole_h=(0.007, 0.008), lip=0.002, heel=0.014, spring=0.010, padded=0.002, n=60, rows=9, toebox=0.023, toe=0.52)
    U = I["U"]; n = I["n"]; rows = []                       # the strap across the instep
    for a in range(-14, 15):
        i = a % n; p = lambda q: U[int(q)][i].lerp(U[min(int(q) + 1, 9)][i], q % 1)
        hi = 7.9; lo = 6.0; c = [p(lo), p((lo + hi) / 2), p(hi)]; nn = (U[5][(i + 1) % n] - U[5][i - 1]).cross(c[2] - c[0]).normalized(); nn = nn if nn.z > 0 else -nn; rows.append([c[0] - nn * 0.0006, c[0] + nn * 0.0015, c[1] + nn * 0.0026, c[2] + nn * 0.0022, c[2] - nn * 0.0006])
    q = loft(rows, M, "strap", closed=False, caps=False, angle=50); s = sum(f.normal.z * f.area for f in q.data.polygons); q.data.flip_normals() if s < 0 else None; P.append(q); return pair(name, P, W + 0.016, 2)


def flats(name):
    L, W = 0.248, 0.084; y = lambda t: -L / 2 + L * t; M = "suede-beige"
    O = [(0, y(0.215), 0.034), (0.020, y(0.24), 0.034), (0.032, y(0.36), 0.032), (0.032, y(0.55), 0.034), (0.029, y(0.74), 0.041), (0.026, y(0.88), 0.049), (0.016, y(0.955), 0.055), (0, y(0.972), 0.057), (-0.016, y(0.955), 0.055), (-0.026, y(0.88), 0.049), (-0.027, y(0.74), 0.041), (-0.028, y(0.55), 0.034), (-0.031, y(0.36), 0.032), (-0.020, y(0.24), 0.034)]
    P, I = shoe(L, W, O, M, "rubber-black", "leather-band-tan", sole_h=(0.005, 0.006), lip=0.0012, heel=0.006, spring=0.005, padded=0.0012, n=44, rows=7, toe=0.62, deep=0.006, waist=0.78, toebox=0.022); T = I["T"]; P.append(pipe([p + V((0, 0, 0.0004)) for p in T] + [T[0] + V((0, 0, 0.0004))], 0.0016, M, 6, caps=False)); c = min(T, key=lambda p: p.y) + V((0, 0.001, 0.0035))
    for s in (-1, 1): P.append(pipe(curve([c, c + V((s * 0.007, -0.003, 0.003)), c + V((s * 0.017, -0.004, 0.0015)), c + V((s * 0.016, 0.004, 0.0005)), c + V((s * 0.006, 0.002, 0.0015)), c], 0.004), 0.0021, M, 6, flat=0.5)); P.append(pipe([c, c + V((s * 0.006, -0.008, 0.0005)), c + V((s * 0.010, -0.017, -0.002))], 0.0018, M, 6, flat=0.5))
    P.append(pipe([c + V((-0.0032, -0.001, 0.0012)), c + V((0.0032, -0.001, 0.0012))], 0.0030, M, 7)); return pair(name, P, W + 0.014, 2)


# ---------------------------------------------------------------- hats, bags, boxes

def hat(name):
    """Straw sun hat with a dark band, resting on its brim."""
    prof = [(0.0, 0.112), (0.030, 0.1125), (0.055, 0.110), (0.072, 0.103), (0.082, 0.090), (0.0865, 0.072), (0.0885, 0.050), (0.0900, 0.030), (0.0915, 0.016), (0.0950, 0.0085), (0.105, 0.0055), (0.125, 0.0045), (0.145, 0.0040), (0.165, 0.0038), (0.180, 0.0040)]; n = 56
    def at(r, z, a, off=0): w = max(0, (r - 0.09) / 0.09); oval = 1 + 0.07 * math.cos(2 * a); dent = -0.010 * math.exp(-((r - 0.02) / 0.03) ** 2) * (1 + math.cos(2 * a)) / 2 if z > 0.08 else 0; return V((r * math.cos(a) * (2 - oval), r * math.sin(a) * oval, z + off + dent + w * w * (0.012 + 0.010 * math.sin(2 * a + 0.6) + 0.005 * math.sin(5 * a)) + bump((r * math.cos(a), r * math.sin(a), 1), 0.07, 0.0015)))
    top = [[at(max(r, 0.003), z, 2 * math.pi * i / n) for i in range(n)] for r, z in prof]; edge = [[at(0.1815, 0.0030, 2 * math.pi * i / n) for i in range(n)]]; under = [[at(max(r, 0.003), z, 2 * math.pi * i / n, -0.0022) for i in range(n)] for r, z in reversed(prof[8:])]
    o = outward(loft(top + edge + under, "straw-braid", "hat", caps=False, angle=70)); tip = mesh("tip", top[0], [tuple(range(n))], "straw-braid", [(p.x, p.y) for p in top[0]]); tip.data.flip_normals() if tip.data.polygons[0].normal.z < 0 else None
    B = [[at(r, z, 2 * math.pi * i / n) for i in range(n)] for r, z in ((0.0930, 0.0110), (0.0940, 0.0130), (0.0928, 0.0230), (0.0908, 0.0380), (0.0896, 0.0400), (0.0880, 0.0402))]; b = outward(loft(B, "fabric-shell-navy", "band", caps=False)); c = at(0.094, 0.024, 0.15); k = [pipe([c + V((0.001, -0.007, 0.010)), c + V((0.0035, 0, 0)), c + V((0.001, 0.007, -0.010))], 0.0050, "fabric-shell-navy", 7, flat=0.5)]
    j = together(name, [o, tip, b] + k, "shell"); return center(j)


def basket(name, w=0.34, d=0.25, h=0.18, rows=15, stakes=30, contents=None, mat="seagrass-weaver"):
    """Woven from thick weavers around upright stakes, with a braided rim and two handles."""
    B = []; n = stakes * 2; line = lambda k, z: None; a, b = w / 2, d / 2; e = 3.2
    def spot(t, z, off): x, y = math.cos(t), math.sin(t); r = (abs(x) ** e + abs(y) ** e) ** (-1 / e); g = 0.86 + 0.14 * (z / h) ** 0.6; nn = V((x * abs(x) ** 1.2 / a, y * abs(y) ** 1.2 / b, 0)).normalized(); return V((x * r * a * g, y * r * b * g, z)) + nn * off, nn
    T = []; m = 720; L = [spot(2 * math.pi * k / m, h, 0)[0] for k in range(m + 1)]; s = np.concatenate([[0], np.cumsum([(q - p).length for p, q in zip(L, L[1:])])]); T = np.interp(np.arange(n) / n * s[-1], s, np.arange(m + 1) / m * 2 * math.pi); rh = h / rows; R = rh * 0.60
    for r in range(rows):
        z = rh * (r + 0.5); ring = []
        for k in range(n):
            wave = (0.0034 if k % 2 == 0 else 0) * (1 if (k // 2 + r) % 2 else -1); p, nn = spot(T[k], z + 0.0008 * math.sin(k * 1.7 + r), wave); ring.append([p + V((0, 0, 1)) * math.sin(q) * R + nn * math.cos(q) * R * 0.62 for q in (math.radians(v) for v in (100, 32, -32, -100))])
        ring.append(ring[0]); o = outward_ring(loft(ring, mat, "weaver", caps=False, angle=80, shift=(0, r * 0.37))); swap(o, mat); B.append(o)
    ring = []
    for k in range(n * 2):                                 # rim: two strands twisted
        t = np.interp((k / (n * 2)) * s[-1], s, np.arange(m + 1) / m * 2 * math.pi); p, nn = spot(t, h + 0.004, 0); u = 1 + 0.16 * math.sin(k * math.pi); ph = k * 0.9; ring.append([p + V((0, 0, 1)) * math.sin(q) * 0.0085 * (1 + 0.14 * math.cos(2 * q - ph)) + nn * math.cos(q) * 0.0085 * (1 + 0.14 * math.cos(2 * q - ph)) for q in (i * 2 * math.pi / 6 for i in range(6))])
    ring.append(ring[0]); o = outward_ring(loft(ring, mat, "rim", caps=False, angle=80)); swap(o, mat); B.append(o)
    for sgn in (-1, 1): x = sgn * (a + 0.001); H = curve([(x - sgn * 0.004, -0.052, h - 0.030), (x + sgn * 0.004, -0.050, h + 0.004), (x + sgn * 0.006, -0.036, h + 0.036), (x + sgn * 0.006, 0, h + 0.050), (x + sgn * 0.006, 0.036, h + 0.036), (x + sgn * 0.004, 0.050, h + 0.004), (x - sgn * 0.004, 0.052, h - 0.030)], 0.009); o = pipe(H, [0.0062 * (1 + 0.10 * math.sin(i * 2.4)) for i in range(len(H))], mat, 7); swap(o, mat); B.append(o)
    F = [spot(t, 0.004, -0.004)[0] for t in T]; q = mesh("floor", F, [tuple(range(n))], mat, [(p.x, p.y) for p in F]); q.data.flip_normals() if q.data.polygons[0].normal.z < 0 else None; B.append(q)
    return B + (contents(w, d, h) if contents else [])


def outward_ring(o):
    # the loop is a closed tube: the outer half must look out
    out = sum(p.normal.dot(V((p.center.x, p.center.y, 0)).normalized()) * p.area * (V((p.center.x, p.center.y, 0)).length) for p in o.data.polygons)
    if out < 0: o.data.flip_normals()
    return o


def swap(o, mat):
    """Turns the texture so that it runs along a tube instead of around it."""
    su, sv = material_spec(mat).get("size_m", [1, 1]); lay = o.data.uv_layers[0]
    for l in lay.data: l.uv = (l.uv.y * sv / su, l.uv.x * su / sv)


def umbrella(name):
    """A black stick umbrella, rolled and strapped, hanging by its crook. Origin: the inside top of the crook."""
    W, C = "wood-walnut-warm", "cloth-umbrella-black"; r = 0.0085; R = 0.036; c = V((0, 0, -R)); P = [c + V((math.cos(a) * (R + r), 0, math.sin(a) * (R + r))) for a in (math.radians(q) for q in range(200, -1, -20))]; P = [P[0] + V((0.001, 0, -0.016))] + P + [V((R + r, 0, -R - 0.045)), V((R + r, 0, -R - 0.105))]; B = [pipe(P, [r * 0.92] + [r] * (len(P) - 1), W, 12)]; x = R + r; swap(B[0], W); z = -R - 0.105
    for q in (lathe("ring", [(0.0088, 0.0), (0.0098, 0.0008), (0.0098, 0.0125), (0.0088, 0.0135)], "metal-nickel-brushed", segments=20), lathe("shaft", [(0.0042, -0.06), (0.0042, 0.0)], "metal-black", segments=10)): B.append(put(q, (x, 0, z - 0.002)))
    top, L = z - 0.045, 0.60; rings = []; n = 32                                                         # the canopy, eight panels wound around the shaft
    for k in range(27):
        t = k / 26; rad = 0.0125 + 0.0155 * math.sin(math.pi * min(1, (0.10 + t * 0.95))) ** 0.8 if t < 0.94 else 0.0125 - 0.006 * (t - 0.94) / 0.06; rad *= 0.80 if abs(t - 0.24) < 0.021 else 1; tw = t * 2.6; ring = []
        for i in range(n): a = 2 * math.pi * i / n; saw = ((a * 8 / (2 * math.pi)) % 1); f = 1 + 0.17 * (saw - 0.5) * (1 if 0.02 < t < 0.97 else 0.3) + 0.05 * math.sin(3 * a + 5 * t); ring.append(V((x + math.cos(a + tw) * rad * f, math.sin(a + tw) * rad * f, top - L * t)))
        rings.append(ring)
    o = outward(loft(rings, C, "canopy", angle=42)); B.append(o); z = top - 0.24 * L; sr = 0.0225; B.append(outward(loft([[V((x + math.cos(a) * q, math.sin(a) * q, z + h_)) for a in (2 * math.pi * i / 24 for i in range(24))] for q, h_ in ((sr, -0.010), (sr + 0.0016, -0.0085), (sr + 0.0016, 0.0085), (sr, 0.010))], C, "strap", caps=False))); q = lathe("snap", [(0, 0.0030), (0.0045, 0.0026), (0.0058, 0.0010), (0.0060, 0)], "metal-nickel-brushed", segments=14); B.append(put(q, (x, -sr - 0.0014, z), (90, 0, 0)))
    B.append(put(lathe("tip", [(0, -0.072), (0.0026, -0.071), (0.0036, -0.066), (0.0044, -0.020), (0.0072, -0.004), (0.0074, 0.006), (0.0050, 0.010)], "metal-nickel-brushed", segments=16), (x, 0, top - L))); return together(name, B, "dynamic")


def tote(name):
    """A canvas tote hanging flat from a small hook on a side wall. Origin on the wall behind the hook; the bag hangs at y < 0."""
    M = "cloth-canvas-natural"; w, h = 0.38, 0.40; H = V((0, -0.036, 0)); top = -0.300; B = []; att = 0.085
    def sheet(front):
        rows = []; nx, nz = 24, 20
        for j in range(nz + 1):
            t = j / nz; row_ = []
            for i in range(nx + 1):
                u = -1 + 2 * i / nx; dip = 0.020 * (1 - math.exp(-((abs(u) * w / 2 - att) / 0.05) ** 2)) * (1 - t) ** 2.5; side = abs(u) ** 3; droop = 0.016 * side * (1 - t); x = u * w / 2 * (1 - 0.050 * (1 - t) ** 1.5 - 0.012 * math.sin(math.pi * t)); belly = (1 - u * u) ** 0.55 * math.sin(math.pi * (0.10 + 0.86 * t)) ** 0.7
                pull = math.exp(-t * 3.0) * 0.0052 * math.cos((abs(u) * w / 2 - att) * 95) * math.exp(-((abs(u) * w / 2 - att) / 0.075) ** 2); y = (0.0030 + 0.019 * belly) * (1 if front else -0.35) + (pull + bump((u * 0.3, t * 0.5, 7 if front else 2), 0.10, 0.0065) * min(1, t * 3)) * (1 if front else 0.4) * (1 - u ** 8)
                row_.append(V((x, -0.018 - y, top - dip - droop - h * t * (1 - 0.012 * (1 - u * u)))))
            rows.append(row_)
        return rows
    F, K = sheet(True), sheet(False); loops = [f + k[::-1] for f, k in zip(F, K)]; o = loft(loops, M, "bag", caps=False, angle=80); outward(o); bottom = mesh("bottom", loops[-1], [tuple(range(len(loops[-1])))], M, [(p.x, p.y) for p in loops[-1]]); bottom.data.flip_normals() if bottom.data.polygons[0].normal.z > 0 else None; B += [o, bottom]
    I = [[p + V((0, 0.0016 if q <= 24 else -0.0016, 0)) for q, p in enumerate(l)] for l in loops[:6]]; o = loft(I, M, "inside", caps=False, angle=80); outward(o); o.data.flip_normals(); B.append(o); rim = loft([[p + V((0, 0, 0)) for p in loops[0]], I[0]], M, "rim", caps=False); rim.data.flip_normals() if sum(p.normal.z * p.area for p in rim.data.polygons) < 0 else None; B.append(rim)
    hem = []; 
    for front in (True, False):
        S = F if front else K; s = -1 if front else 1; hook_y = H.y + (-0.0045 if front else 0.0045)
        for x0 in (-att, att):
            i = round((x0 / (w / 2 * 0.95) + 1) * 12); a, b, c = S[4][i], S[2][i], S[0][i]; sx = math.copysign(1, x0); P = [a, b, c, c.lerp(V((sx * 0.018, hook_y, -0.012)), 0.35) + V((sx * 0.012, 0, 0)), V((sx * 0.030, hook_y, -0.060)), V((sx * 0.0125, hook_y, -0.0085)), V((0, hook_y, 0.0020))]; L = [V(p) for p in curve(P, 0.018)]; rows = []
            for k, p in enumerate(L):
                d = (L[min(k + 1, len(L) - 1)] - L[max(k - 1, 0)]).normalized(); nn = V((0, s, 0)); nn = (nn - d * nn.dot(d)).normalized(); sd = d.cross(nn).normalized(); e = 0.0020 if k < 9 else 0.0; rows.append([p + sd * q * 0.0125 + nn * (v + e * 0.6) for q, v in ((-1, 0), (-0.95, 0.0022), (0.95, 0.0022), (1, 0))])
            B.append(outward(loft(rows, M, "handle", angle=50)))
    N = "metal-nickel-brushed"; B += [put(lathe("plate", [(0, 0.0040), (0.0120, 0.0040), (0.0150, 0.0025), (0.0160, 0)], N, segments=24), (0, 0, -0.004), (90, 0, 0)), pipe(curve([(0, -0.003, -0.004), (0, -0.018, -0.007), (0, -0.036, -0.0045), (0, -0.050, 0.004), (0, -0.056, 0.016)], 0.005), 0.0042, N, 10), put(lathe("ball", [(0, 0.0070), (0.0040, 0.0060), (0.0068, 0.0020), (0.0068, -0.0020), (0.0040, -0.0060), (0, -0.0070)], N, segments=16), (0, -0.0565, 0.019))]
    return together(name, B, "shell")


def duffel(name):
    """A blue sports bag with black trim, a zipper on top, web handles, and a side pocket. Standing on its flat bottom, half full."""
    M, K = "cloth-nylon-blue", "fabric-speaker-black"; L, D, Hh = 0.48, 0.25, 0.25; B = []; n = 44; xs = np.linspace(-L / 2, L / 2, 29)
    def sec(x, grow=0.0, count_=n):
        f = abs(x) / (L / 2); out = []; sag = 0.020 * math.exp(-(x / 0.10) ** 2) + 0.006 * math.sin(x * 21 + 0.6)
        for i in range(count_):
            a = -math.pi / 2 + 2 * math.pi * i / count_; c, s = math.cos(a), math.sin(a); e = 2.7; r = (abs(c) ** e + abs(s) ** e) ** (-1 / e); y, z = c * r * D / 2, s * r * Hh / 2; up = (z / Hh + 0.5); z -= sag * up ** 1.4; q = (x, y, z); w = bump(q, 0.095, 0.0085, 3) + bump(q, 0.042, 0.0030, 8); k = 1 + (grow + w * min(1, up * 4)) / (D / 2) - 0.05 * f ** 6; out.append(V((x, y * k, max(-Hh / 2, z * (k if z > -Hh / 2 + 0.01 else 1)))))
        return out
    o = outward(loft([sec(x) for x in xs], M, "body", caps=False, angle=80)); swap(o, M); B.append(o)
    for s in (-1, 1):                                      # round end panels, a little domed, with piping
        E = sec(s * L / 2); c = sum(E, V()) / n; rings = [E] + [[c + (p - c) * k + V((s * d, 0, 0)) for p in E] for k, d in ((0.93, 0.006), (0.70, 0.013), (0.40, 0.016), (0.05, 0.017), (0.002, 0.017))]; o = loft(rings, M, "end", caps=False, angle=80); t = sum(p.normal.x * s * p.area for p in o.data.polygons); o.data.flip_normals() if t < 0 else None; B.append(o); P = [c + (p - c) * 1.004 for p in E]; B.append(pipe(P + [P[0]], 0.0038, K, 6, caps=False))
    top = lambda x, off=0.0: V((x, 0, sum(p.z for p in sorted(sec(x), key=lambda p: -p.z)[:5]) / 5 + 0.0012 + off)); Z = [top(x, 0.0008) for x in np.linspace(-L / 2 + 0.012, L / 2 - 0.012, 24)]
    def ribbon(line, wide, mat, thick, up=None):
        rows = []
        for k, p in enumerate(line): d = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized(); nn = up(k) if up else V((0, 0, 1)); nn = (nn - d * nn.dot(d)).normalized(); sd = d.cross(nn); rows.append([p + sd * a * wide / 2 + nn * b for a, b in ((-1, -0.001), (-0.94, thick), (0.94, thick), (1, -0.001))])
        o = outward(loft(rows, mat, "ribbon", angle=50)); swap(o, mat); return o
    B += [ribbon(Z, 0.034, K, 0.0016), ribbon(Z, 0.0065, "plastic-black-satin", 0.0034)]; p = Z[4]; B += [box("slider", p + V((-0.008, -0.0055, 0.002)), p + V((0.008, 0.0055, 0.0075)), "metal-nickel-brushed", bevel=0.0015, role="dynamic"), ribbon([p + V((0.006, 0, 0.0072)), p + V((0.022, 0.003, 0.0064)), p + V((0.044, 0.006, 0.0050))], 0.009, K, 0.0024)]
    def at(x, a_deg, off):                                 # a place on the side of the bag
        S = sec(x, 0, 180); i = round((a_deg + 90) / 2) % 180; p = S[i]; q = (S[(i + 3) % 180] - S[i - 3]).normalized(); nn = V((0, q.z, -q.y)); return p + nn * off, nn
    for s, sg in ((0, 1), (180, -1)):
        for x in (-0.105, 0.105):                          # web straps up the sides, going over into the handles
            A = [at(x, s + sg * a, 0.0010) for a in range(-66, 57, 9)]; Q = [q for q, _ in A]; N = [v for _, v in A]; B.append(ribbon(Q, 0.030, K, 0.0022, lambda k, N=N: N[k]))
        a, b = (at(q, s + sg * 47, 0.0034)[0] for q in (-0.105, 0.105)); a1, b1 = (at(q, s + sg * 53, 0.0050)[0] for q in (-0.104, 0.104)); y = sg * 0.030; arch = [V(p) for p in curve([a, a1, V((-0.092, a.y * 0.80, a.z + 0.045)), V((-0.050, y * 1.5, a.z + 0.090)), V((0, y * 1.1, a.z + 0.098)), V((0.050, y * 1.5, b.z + 0.090)), V((0.092, b.y * 0.80, b.z + 0.045)), b1, b], 0.014)]; m = len(arch); B.append(ribbon(arch, 0.028, K, 0.0026, lambda k, m=m, sg=sg: V((0, sg, 0.35))))
    G = []; pk = [(-0.082, -38), (0.082, -38), (0.082, 26), (-0.082, 26)]; rows = []
    for j in range(9): rows.append([at(-0.082 + 0.164 * i / 10, 180 - (-40 + 64 * j / 8), 0.0050 if 0 < i < 10 and 0 < j < 8 else 0.0002)[0] for i in range(11)])
    o = loft(rows, M, "pocket", closed=False, caps=False, angle=80); t = sum(p.normal.y * p.area for p in o.data.polygons); o.data.flip_normals() if t > 0 else None; B.append(o); Q = [at(-0.076 + 0.152 * i / 10, 180 - 15, 0.0058) for i in range(11)]; B.append(ribbon([q for q, _ in Q], 0.012, K, 0.0016, lambda k: Q[k][1])); j = together(name, B, "shell"); return center(j)


def storage_box(name, w=0.38, d=0.28, h=0.20, cloth="fabric-sofa-gray"):
    B = [box("box", (-w / 2 + 0.004, -d / 2 + 0.004, 0), (w / 2 - 0.004, d / 2 - 0.004, h - 0.010), cloth, bevel=0.0022), box("lid", (-w / 2, -d / 2, h - 0.050), (w / 2, d / 2, h), cloth, bevel=0.0026)]; y = -d / 2 + 0.004; z = 0.082; N = "metal-nickel-brushed"
    f = [box("frame", (-0.042, y - 0.0016, z + a), (0.042, y, z + b), N, bevel=0.0005) for a, b in ((-0.024, -0.0195), (0.0195, 0.024))] + [box("frame", (a, y - 0.0016, z - 0.024), (b, y, z + 0.024), N, bevel=0.0005) for a, b in ((-0.042, -0.0375), (0.0375, 0.042))] + [box("card", (-0.038, y - 0.0007, z - 0.020), (0.038, y - 0.0001, z + 0.020), "paint-e8e4d8", bevel=0)]
    return together(name, B + f)



def carton(name, w=0.40, d=0.30, h=0.24):
    """A plain moving box, closed: two flaps that meet in the middle, a strip of paper tape over them, and a blank label at the front."""
    M = "cardboard-kraft"; t = 0.004; B = [box("side", (-w / 2, -d / 2, 0), (w / 2, d / 2, h - t), M, bevel=0.0022)]
    for s in (-1, 1): B.append(box("flap", (-w / 2 + 0.0015, min(s * 0.0009, s * (d / 2 - 0.0008)), h - t), (w / 2 - 0.0015, max(s * 0.0009, s * (d / 2 - 0.0008)), h), M, bevel=0.0012))
    T = "paper-tape-tan"; B.append(box("tape", (-w / 2 + 0.0003, -0.025, h - 0.0002), (w / 2 - 0.0003, 0.025, h + 0.0003), T, bevel=0))
    for s in (-1, 1): B.append(box("tape", (min(s * (w / 2 - 0.0002), s * (w / 2 + 0.0004)), -0.025, h - 0.065), (max(s * (w / 2 - 0.0002), s * (w / 2 + 0.0004)), 0.025, h + 0.0003), T, bevel=0))
    B.append(box("card", (-0.055, -d / 2 - 0.0004, h * 0.52), (0.055, -d / 2 + 0.0002, h * 0.52 + 0.062), "paint-e8e4d8", bevel=0)); return together(name, B)


def shoe_boxes(name):
    """Three lidded shoe boxes on a pile, reused for small things."""
    B = []; z = 0.0
    for w, d, h, turn, col, lid in ((0.330, 0.200, 0.115, 1.5, "paint-e8e4d8", "paint-2f4a3c"), (0.320, 0.190, 0.110, -2.5, "cardboard-kraft", "cardboard-kraft"), (0.300, 0.180, 0.105, 2.0, "paint-23405e", "paint-23405e")):
        q = [box("box", (-w / 2 + 0.002, -d / 2 + 0.002, 0), (w / 2 - 0.002, d / 2 - 0.002, h - 0.003), col, bevel=0.0012), box("lid", (-w / 2, -d / 2, h - 0.032), (w / 2, d / 2, h), lid, bevel=0.0016), box("card", (-0.034, -d / 2 + 0.0015, h * 0.22), (0.034, -d / 2 + 0.0024, h * 0.22 + 0.034), "paint-e8e4d8", bevel=0)]
        for o in q: put(o, (0, 0, z), (0, 0, turn)); B.append(o)
        z += h
    return center(together(name, B))


def games(name):
    """Four original board games on a pile. Every side comes from one printed sheet, 0.8 m across."""
    M = "label-board-games"; S = 0.8; B = []; z = 0.0; r = random.Random(4)
    for id, w, d, h, sx, sy, turn, col in (("trail", 0.300, 0.300, 0.070, 0.0, 0.0, 2, "paint-2f4a3c"), ("harbor", 0.295, 0.295, 0.060, 0.32, 0.0, -3, "paint-23405e"), ("tiles", 0.268, 0.200, 0.048, 0.0, 0.32, 4, "paint-c8743a"), ("owls", 0.200, 0.145, 0.042, 0.32, 0.32, -7, "paint-43355c")):
        o = box(id, (-w / 2, -d / 2, 0), (w / 2, d / 2, h - 0.0016), col, bevel=0.0012); lid = [(-w / 2 - 0.0016, -d / 2 - 0.0016, 0.006), (w / 2 + 0.0016, d / 2 + 0.0016, h)]; q = box(id + "-lid", *lid, M, bevel=0.0016); me = q.data; lay = me.uv_layers.new(name="UVMap"); W, D = w + 0.0032, d + 0.0032; hh = h - 0.006; X, Y = sx, sy                             # sheet place in meters from the top left: the top, then a side strip under it
        for p in me.polygons:
            n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                if ax == 2: u, v = X + c.x + W / 2, Y + D / 2 - c.y
                else:
                    a, l = (c.x * (1 if n.y < 0 else -1), W) if ax == 1 else (c.y * (1 if n.x > 0 else -1), D); x0, y0 = STRIP[id]; u, v = x0 + a + W / 2 if ax == 1 else x0 + (a / l + 0.5) * W, y0 + h - c.z
                lay.data[li].uv = (u / S, 1 - v / S)
        spot = (r.uniform(-0.008, 0.008), r.uniform(-0.008, 0.008), z); [put(t, spot, (0, 0, turn)) for t in (o, q)]
        B += [o, q]; z += h + 0.0002
    return center(together(name, B, "shell"))


STRIP = {"trail": (0.0, 0.540), "harbor": (0.32, 0.540), "tiles": (0.0, 0.625), "owls": (0.32, 0.625)}

THINGS = {
    **{f"closet-rod-shelf-{round(w * 100)}": (lambda n, w=w: rod_shelf(w)) for w in (1.244, 1.234, 1.209, 1.138, 1.116, 0.941)},
    "closet-shelves-white-46": lambda n: shelves(0.458, 0.40, (0.42, 0.80, 1.18, 1.56)),
    "closet-shelves-white-121": lambda n: shelves(1.209, 0.40, (0.40, 0.80, 1.20, 1.60), lip=0.022),
    "sweaters-folded-stack": lambda n: pile([(0.285, 0.250, 0.0150, "knit-wool-navy", False), (0.280, 0.246, 0.0155, "fleece-heather", False), (0.276, 0.244, 0.0145, "knit-wool-teal", False), (0.272, 0.240, 0.0150, "knit-wool-mustard", False)], n, 3),
    "towels-folded-stack-white": lambda n: pile([(0.330, 0.270, 0.0105, "towel-terry-white", True)] * 4, n, 5, 0.042),
    "towels-folded-stack-beige": lambda n: pile([(0.330, 0.270, 0.0105, "towel-terry-beige", True)] * 3, n, 6, 0.042),
    "towels-folded-stack-slate": lambda n: pile([(0.200, 0.250, 0.0100, "towel-terry-slate", True)] * 3 + [(0.190, 0.160, 0.0085, "towel-terry-slate", True)], n, 7, 0.042),
    "linens-folded-stack": lambda n: pile([(0.340, 0.280, 0.0120, "fabric-percale-white", True), (0.335, 0.276, 0.0100, "fabric-cotton-ice", True), (0.325, 0.272, 0.0110, "cloth-stripe-blue", True), (0.290, 0.240, 0.0085, "fabric-percale-white", True)], n, 8, 0.042),
    "sneakers-pair": lambda n: sneakers(n), "sneakers-kids-pair": lambda n: sneakers(n, 0.215, 0.083, "cloth-nylon-blue", "leather-white-shoe", k=0.78, straps=True), "boots-pair": boots, "loafers-pair": loafers, "flats-pair": flats,
    "hat-straw": hat, "basket-woven": lambda n: center(together(n, basket(n))), "umbrella-black-folded": umbrella, "tote-canvas": tote, "bag-sports-blue": duffel, "storage-box-lid-gray": storage_box, "storage-box-lid-tan": lambda n: storage_box(n, 0.42, 0.32, 0.26, "fabric-canvas-tan"), "box-carton-taped": carton, "box-carton-taped-small": lambda n: carton(n, 0.32, 0.26, 0.19), "shoe-boxes-stack": shoe_boxes, "board-games-stack": games,
}


def thing(id): return THINGS[id](id)
