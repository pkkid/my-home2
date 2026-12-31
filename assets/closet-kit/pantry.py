"""Everything in the pantry. Fronts face -Y. Printed labels lie on the sheets drawn by sheets.py, food textures come from grains.py."""
from things import *
from things import TRIM, bump, fold, swap
BOXES, SMALL = "label-pantry-boxes", "label-pantry-small"
SHELF_TOPS = (0.36, 0.72, 1.07, 1.41, 1.75); DEEP = 0.42


def sheet_uv(o, S, place):
    """place(point, normal) gives millimeters from the top left of the sheet S millimeters wide."""
    me = o.data; lay = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        for li in p.loop_indices: u, v = place(me.vertices[me.loops[li].vertex_index].co, p.normal); lay.data[li].uv = (u / S, 1 - v / S)
    return o


def spin(profile, mat, at=(0, 0, 0), seg=32, role="dynamic", name="part"): return put(lathe(name, profile, mat, segments=seg, role=role), at)


def wrap(R, z0, z1, x, y, w, h, at, mat=SMALL, S=500, turn=0.0, seg=32, arc=None, role="shell"):
    """A printed label around a cylinder, whole or over an arc in millimeters. Its middle faces -Y, turned by degrees."""
    full = arc is None; a = 2 * math.pi if full else arc / 1000 / R; n = seg if full else max(5, round(seg * a / 6.283)); V_, F, U = [], [], []
    for i in range(n + 1):
        t = -math.pi / 2 + math.radians(turn) + (i / n - (0.25 if full else 0.5)) * a
        V_ += [(at[0] + math.cos(t) * R, at[1] + math.sin(t) * R, at[2] + z) for z in (z0, z1)]
    for i in range(n): u, v = (x + w * i / n) / 1000, (x + w * (i + 1) / n) / 1000; F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)); U += [(u, (S - y - h) / 1000), (v, (S - y - h) / 1000), (v, (S - y) / 1000), (u, (S - y) / 1000)]
    return mesh("label", V_, F, mat, U, role, 60)


# ---------------------------------------------------------------- boxes, cans

def cereal_box(k):
    """One of the four boxes. shut: its lid, open: the lid folded up over the bag inside."""
    sx, sy, top = ((0, 0, "paint-b4372a"), (250, 0, "paint-2f7d74"), (500, 0, "paint-26443c"), (0, 290, "paint-5a2f22"))[k]; w, d, h = 0.19, 0.06, 0.28; o = box("carton", (-w / 2, -d / 2, 0), (w / 2, d / 2, h), BOXES, bevel=0.0011)
    for v in o.data.vertices: c = v.co; q = max(0, 1 - (abs(c.x) / (w / 2)) ** 2) * math.sin(math.pi * c.z / h); c.y += math.copysign(0.0015 * q, c.y)
    def place(c, n):
        if abs(n.y) > 0.6: return sx + (c.x * (1 if n.y < 0 else -1) / w + 0.5) * 190, sy + (1 - c.z / h) * 280
        if abs(n.x) > 0.6: return sx + 190 + (c.y * (1 if n.x > 0 else -1) / d + 0.5) * 60, sy + (1 - c.z / h) * 280
        return sx + 196 + (c.y / d + 0.5) * 40, sy + 20 + (c.x / w + 0.5) * 150
    sheet_uv(o, 800, place); u, e = w / 2 - 0.0014, d / 2 - 0.0012; together("box", [o])
    together("shut", [box("flap", (-u, -e, h - 0.0002), (u, e - 0.0075, h + 0.0009), top, bevel=0.0003), box("under", (-u, -e, h - 0.0004), (u, e, h + 0.0003), top, bevel=0)])
    up = lambda n, at, turn: put(box(n, (-u, -0.0003, 0), (u, 0.0003, 0.026), "paper-carton-white", bevel=0), at, turn)
    together("open", [box("dark", (-u + 0.0015, -e + 0.0015, h - 0.0002), (u - 0.0015, e - 0.0015, h + 0.0002), "food-chocolate", bevel=0), box("bag", (-u + 0.012, -e + 0.012, h), (u - 0.012, e - 0.020, h + 0.0015), "plastic-milky", bevel=0.0005), up("front", (0, -e, h - 0.001), (35, 0, 0)), up("back", (0, e, h - 0.001), (-14, 0, 0))])


CANS = ((0, 0), (250, 0), (0, 104), (250, 104), (0, 208)); R0 = 0.236 / (2 * math.pi)
def can(k, at, turn):
    M = "metal-can-end"; R = R0; H = 0.112
    p = [(0, 0.0004), (R - 0.0022, 0), (R + 0.0007, 0.0008), (R + 0.0008, 0.0030), (R - 0.0008, 0.0055), (R - 0.0008, H - 0.0055), (R + 0.0008, H - 0.0030), (R + 0.0006, H - 0.0006), (R - 0.0014, H), (R - 0.0040, H - 0.0042), (R - 0.0085, H - 0.0046), (R - 0.0100, H - 0.0038), (R - 0.0140, H - 0.0046), (0, H - 0.0044)]
    return [spin(p, M, at, 28, "shell"), wrap(R, 0.0072, H - 0.0072, *CANS[k], 236, 98, at, turn=turn, seg=28)]


def cans(name):
    r = random.Random(6); B = []; s = 0.081
    for k, (i, j, l) in enumerate(((0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (0, 0, 1), (2, 0, 1), (0, 1, 0), (1, 1, 0), (2, 1, 0), (3, 1, 0))):
        what = [0, 1, 2, 3, 4, 0, 2, 0, 1, 2, 3][k]; B += can(what, (i * s + r.uniform(-0.0015, 0.0015), j * s + r.uniform(-0.001, 0.004), 0.1121 * l), r.uniform(-16, 16))
    return center(together(name, B))


# ---------------------------------------------------------------- jars and bottles

def jars(name):
    """Four square-shouldered glass jars with bamboo lids: rice, beans, oats, flour."""
    r = random.Random(3); B = []
    for k, (food, H, fill) in enumerate((("food-rice", 0.205, 0.80), ("food-beans-red", 0.170, 0.86), ("food-oats", 0.205, 0.72), ("paint-f1ebdd", 0.170, 0.78))):
        at = (k * 0.121, r.uniform(-0.003, 0.004), 0); R = 0.0525; T = H * fill
        B.append(spin([(0, 0.0012), (R - 0.008, 0.0), (R - 0.003, 0.0014), (R - 0.0006, 0.0050), (R, 0.010), (R, H - 0.026), (R - 0.0014, H - 0.018), (R - 0.0055, H - 0.011), (R - 0.0075, H - 0.007), (R - 0.0075, H)], "glass-container", at, 40)); n = 32; ri = R - 0.0030; body = []
        for z, q in ((0.0045, 0.90), (0.0075, 1), (T * 0.5, 1), (T, 1)): body.append([V((math.cos(a) * ri * q, math.sin(a) * ri * q, z + (0.0035 * math.sin(a * 2 + k) + 0.002 * math.sin(3 * a) if z == T else 0))) for a in (2 * math.pi * i / n for i in range(n))])
        c = V((0, 0, T + 0.004)); top = [[c + (p - c) * q + V((0, 0, bump((p.x * q, p.y * q, k), 0.03, 0.002))) for p in body[-1]] for q in (0.72, 0.38, 0.06)]; o = outward(loft(body, food, "food", caps=False, angle=70)); B.append(put(o, at)); o = outward(mesh("top", [p for q in [body[-1]] + top for p in q], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)] + [tuple(3 * n + i for i in range(n))], food)); o.data.flip_normals() if sum(p.normal.z * p.area for p in o.data.polygons) < 0 else None; world_uv(o); put(o, at); B.append(o)
        W = "bamboo-butcher-block"; L = [(0, H - 0.004), (R - 0.0100, H - 0.004), (R - 0.0100, H + 0.0004), (R - 0.0004, H + 0.0006), (R + 0.0006, H + 0.0020), (R + 0.0006, H + 0.0150), (R - 0.0010, H + 0.0172), (0, H + 0.0175)]; o = spin(L, W, (0, 0, 0), 40); world_uv(o); put(o, at); B.append(o); B.append(spin([(R - 0.0076, H - 0.0024), (R - 0.0062, H - 0.0010), (R - 0.0060, H + 0.0004)], "silicone-white", at, 40))
        B.append(wrap(R + 0.00035, H * 0.36, H * 0.36 + 0.036, 250 + [0, 1, 0, 1][k] * 68, 340 + [0, 0, 1, 1][k] * 42, 62, 36, at, turn=r.uniform(-7, 7), arc=62, seg=48, role="dynamic"))
    return center(together(name, B, "dynamic"))


def spices(name):
    """Six small glass jars with black lids in one row."""
    r = random.Random(9); B = []; R = 0.0215; H = 0.082
    for k, c in enumerate(("8c3f26", "8f6c40", "5f6642", "b98a30", "3a3631", "7a4a2c")):
        at = (k * 0.0485, r.uniform(-0.002, 0.002), 0); B.append(spin([(0, 0.0008), (R - 0.003, 0), (R - 0.0005, 0.0016), (R, 0.004), (R, H - 0.012), (R - 0.002, H - 0.006), (R - 0.004, H - 0.002)], "glass-container", at, 28)); f = H * (0.62 + 0.13 * r.random()); B.append(spin([(0, 0.0025), (R - 0.0024, 0.003), (R - 0.0022, 0.006), (R - 0.0022, f), (R * 0.5, f + 0.0016), (0, f + 0.0010)], "paint-" + c, at, 24))
        B.append(spin([(R - 0.0030, H - 0.0035), (R + 0.0002, H - 0.0035), (R + 0.0006, H - 0.0028), (R + 0.0006, H + 0.0135), (R - 0.0006, H + 0.0150), (0, H + 0.0152)], "plastic-black-satin", at, 28)); B.append(wrap(R + 0.0003, 0.022, 0.048, k * 40, 414, 34, 26, at, turn=r.uniform(-9, 9), arc=34, seg=36, role="dynamic"))
    return center(together(name, B, "dynamic"))


def bottles(name):
    """Olive oil, red wine vinegar, and sunflower oil."""
    B = []; r = random.Random(5)
    for k, (glass, R, H, lx, cap) in enumerate((("glass-bottle-green", 0.0345, 0.275, 0, "metal-black"), ("glass-bottle-olive", 0.0325, 0.285, 84, "foil-burgundy"), ("glass-container", 0.0360, 0.262, 168, "plastic-yellow-gloss"))):
        at = (k * 0.083, r.uniform(-0.003, 0.003), 0); s = H * 0.60; B.append(spin([(0, 0.004), (R - 0.010, 0.0025), (R - 0.004, 0), (R - 0.0010, 0.0016), (R, 0.0050), (R, s), (R - 0.0014, s + 0.010), (R - 0.0062, s + 0.022), (R - 0.0140, s + 0.034), (0.0150, s + 0.046), (0.0136, s + 0.058), (0.0132, H - 0.026), (0.0150, H - 0.024), (0.0150, H - 0.018), (0.0130, H - 0.016)], glass, at, 40)); z = H - 0.030
        if k == 2: q = 0.0022; B.append(spin([(0, 0.005), (R - 0.006, 0.0045), (R - q, 0.0085), (R - q, s), (R - q - 0.0014, s + 0.010), (R - q - 0.0062, s + 0.021), (R - q - 0.0140, s + 0.0325), (0.0130, s + 0.046), (0.0118, s + 0.058), (0.0116, H - 0.044), (0, H - 0.0435)], "oil-sunflower", at, 36))
        B.append(spin([(0.0136, z), (0.0152, z + 0.0004), (0.0156, z + 0.0016), (0.0156, H - 0.0015), (0.0146, H), (0, H + 0.0002)], cap, at, 32)); B.append(spin([(0.0157, z + 0.0085), (0.0159, z + 0.0090), (0.0159, z + 0.0098), (0.0157, z + 0.0103)], cap, at, 32)); B.append(wrap(R + 0.0003, 0.040, 0.132, lx, 312, 78, 92, at, turn=r.uniform(-8, 8), arc=78, seg=48, role="dynamic"))
    return center(together(name, B, "dynamic"))


# ---------------------------------------------------------------- bags

def pasta_bag(food, w, d, h, lab, seed, film):
    """A pillow bag with a sealed back seam, crimped at both ends, standing on its folded bottom."""
    n = 36; rows = 22; R_ = []; r = random.Random(seed)
    for j in range(rows + 1):
        t = j / rows; z = h * t; e = 2.0 + 1.8 * (1 - abs(2 * min(t, 0.75) - 0.75)); full = min(1, (t / 0.05 + 0.62)) if t < 0.05 else 1.0 if t < 0.70 else max(0.018, 1 - ((t - 0.70) / 0.22) ** 1.5); wide = 1.0 - 0.03 * math.sin(math.pi * t) + 0.05 * max(0, t - 0.7) / 0.3; ring = []
        for i in range(n):
            a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); q = (abs(c) ** e + abs(s) ** e) ** (-1 / e); x, y = c * q * w / 2 * wide, s * q * d / 2 * full; k = min(1, t * 6) * full; b = bump((x, y + seed, z), 0.055, 0.0042, seed) + bump((x * 2.2, y, z * 0.8 + seed), 0.030, 0.0026, seed + 2) + max(0, t - 0.55) * 0.010 * math.sin(x * 260 + seed) * (1 if t < 0.93 else 0.2); ring.append(V((x + c * b * k, y + s * b * k * 1.2, z)))
        R_.append(ring)
    cut = 18; o = outward(loft(R_[:cut + 1], food, "bag", caps=False, angle=80)); P = [o, outward(loft(R_[cut:], film, "header", caps=False, angle=80)), mesh("under", R_[0][::-1], [tuple(range(n))], film, [(p.x, p.y) for p in R_[0][::-1]], "shell")]; zt = h - 0.0005; seal = [[V((x, 0.0010 * s_ * (1 if q else 1) + 0.0010 * math.sin(x * 900) * (z > 0), zt + z)) for x, s_ in [(-w / 2 * 1.03 + w * 1.03 * i / 24, -1) for i in range(25)] + [(w / 2 * 1.03 - w * 1.03 * i / 24, 1) for i in range(25)]] for q, z in enumerate((-0.004, 0.0, 0.006, 0.012, 0.018))]; o = outward(loft(seal, film, "seal", angle=60)); P.append(o)
    x0, y0, lw, lh = lab; tree = BVHTree.FromObject(P[0], bpy.context.evaluated_depsgraph_get()); nx, nz = 14, 10; V_, F, U = [], [], []; zc = h * 0.40
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = (i / nx - 0.5) * lw / 1000, zc + (j / nz - 0.5) * lh / 1000; hit = tree.ray_cast(V((x, -1, z)), V((0, 1, 0)))[0]; V_.append((x, (hit.y if hit else -d / 2) - 0.0016, z))
    Y = np.array([v[1] for v in V_]).reshape(nz + 1, nx + 1)                                # a label is stiffer than the bag
    S_ = Y.copy()
    for _ in range(3): S_[1:-1, 1:-1] = (S_[:-2, 1:-1] + S_[2:, 1:-1] + S_[1:-1, :-2] + S_[1:-1, 2:]) / 4; S_ = np.minimum(S_, Y)
    V_ = [(v[0], S_.ravel()[i], v[2]) for i, v in enumerate(V_)]
    for j in range(nz):
        for i in range(nx):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F.append(tuple(b * (nx + 1) + a for a, b in q)); U += [((x0 + lw * a / nx) / 1000, (500 - y0 - lh + lh * b / nz) / 1000) for a, b in q]
    P.append(mesh("label", V_, F, SMALL, U, "shell", 80)); return P


def bags(name):
    B = []
    for k, (food, w, d, h, lab, x, y, turn, film) in enumerate((("food-penne", 0.150, 0.078, 0.205, (250, 208, 100, 60), 0, 0, 4, "paint-1f3f63"), ("food-spaghetti", 0.112, 0.056, 0.262, (356, 208, 100, 60), 0.142, 0.012, -5, "paint-8d2f24"), ("food-lentils", 0.128, 0.070, 0.158, (250, 274, 100, 60), 0.270, 0.0, 3, "paint-6d6b3a"))):
        P = pasta_bag(food, w, d, h, lab, k + 3, film); [put(o, (x, y, 0), (0, 0, turn)) for o in P]; B += P
    return center(together(name, B))


# ---------------------------------------------------------------- baskets

def wire(name, w=0.34, d=0.25, h=0.16):
    """A black wire basket with folded kitchen towels in it."""
    M = "metal-black-powder"; B = []; c = 0.030
    def ring(z, k, r, seg=6):
        a, b = w / 2 * k, d / 2 * k; q = c * k; P = [V((sx * (a - q) + q * math.cos(t), sy * (b - q) + q * math.sin(t), z)) for sx, sy, s in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in (math.radians(s + e) for e in (0, 22.5, 45, 67.5, 90))]; return pipe(P + [P[0], P[1]], r, M, seg, caps=False)
    k = lambda z: 0.90 + 0.10 * z / h
    B += [ring(h, k(h), 0.0030, 8), ring(0.0035, k(0), 0.0024), ring(h * 0.36, k(h * 0.36), 0.0016), ring(h * 0.70, k(h * 0.70), 0.0016)]; T = h - 0.001; z0 = 0.0035
    for i in range(11): x = (i / 10 - 0.5) * (w - 2 * c); B.append(pipe([(x, -d / 2 * k(h), T), (x * 0.95, -d / 2 * k(0) , z0 + 0.006), (x * 0.94, -d / 2 * k(0) + 0.006, z0), (x * 0.94, d / 2 * k(0) - 0.006, z0), (x * 0.95, d / 2 * k(0), z0 + 0.006), (x, d / 2 * k(h), T)], 0.0015, M, 6, up=(1, 0, 0)))
    for i in range(7): y = (i / 6 - 0.5) * (d - 2 * c); B.append(pipe([(-w / 2 * k(h), y, T), (-w / 2 * k(0), y * 0.95, z0 + 0.006), (-w / 2 * k(0) + 0.006, y * 0.94, z0 + 0.0026), (w / 2 * k(0) - 0.006, y * 0.94, z0 + 0.0026), (w / 2 * k(0), y * 0.95, z0 + 0.006), (w / 2 * k(h), y, T)], 0.0015, M, 6, up=(0, 1, 0)))
    for s in (-1, 1): B.append(pipe(curve([(s * w / 2, -0.045, h), (s * (w / 2 + 0.010), -0.043, h + 0.012), (s * (w / 2 + 0.014), -0.030, h + 0.030), (s * (w / 2 + 0.014), 0, h + 0.034), (s * (w / 2 + 0.014), 0.030, h + 0.030), (s * (w / 2 + 0.010), 0.043, h + 0.012), (s * w / 2, 0.045, h)], 0.010), 0.0028, M, 8, up=(1, 0, 0)))
    z = 0.0075
    for i, (fw, fd, t, m) in enumerate(((0.270, 0.196, 0.0070, "fabric-cotton-white"), (0.268, 0.194, 0.0068, "cloth-stripe-blue"), (0.266, 0.196, 0.0070, "fabric-cotton-ice"), (0.264, 0.192, 0.0068, "cloth-stripe-blue"))): q, hh = fold(fw, fd, t, m, z, 40 + i, True, cells=0.034); B += q; z += hh * 0.985
    return center(together(name, B))


def roots(w, d, h):
    """Yellow onions on one side of the basket, potatoes on the other, on a layer that nobody sees."""
    r = random.Random(12); P = []; Q = []
    P.append(put(mesh("deep", [(math.cos(a) * w * 0.44, math.sin(a) * d * 0.42, 0) for a in (i * math.pi / 12 for i in range(24))], [tuple(range(24))], "skin-potato", [(math.cos(i * math.pi / 12) * w * 0.44, math.sin(i * math.pi / 12) * d * 0.42) for i in range(24)], "shell"), (0, 0, h * 0.48)))
    def free(x, y, z, q): return all((V((x, y, z)) - c).length > (q + s) * 0.93 for c, s in Q)
    def drop(q, xs):
        best = None
        for _ in range(400):
            x, y = r.uniform(*xs), r.uniform(-d / 2 + 0.024 + q, d / 2 - 0.024 - q); z = h * 0.48 + q * 0.75
            while not free(x, y, z, q): z += 0.003
            if best is None or z + 0.1 * abs(y) < best[3]: best = (x, y, z, z + 0.1 * abs(y))
        Q.append((V(best[:3]), q)); return best[:3]
    for k in range(7):
        q = r.uniform(0.033, 0.038); at = drop(q, (-w / 2 + 0.024 + q, -0.012)); prof = [(0.0, -0.93), (0.10, -0.95), (0.30, -0.90), (0.62, -0.74), (0.88, -0.42), (1.0, -0.04), (0.96, 0.32), (0.76, 0.64), (0.46, 0.84), (0.22, 0.97), (0.12, 1.12), (0.09, 1.32), (0.0, 1.36)]; n = 20; ring = [[V((math.cos(a) * max(x, 0.004) * q * (1 + 0.03 * math.sin(3 * a + k)), math.sin(a) * max(x, 0.004) * q * (1 + 0.02 * math.sin(2 * a)), z * q * 0.94 + (0.002 * math.sin(4 * a) if z > 1.2 else 0))) for a in (2 * math.pi * i / n for i in range(n))] for x, z in prof]; o = outward(loft(ring, "skin-onion", "onion", angle=80, shift=(r.random(), 0))); put(o, at, (r.uniform(-60, 60), r.uniform(-60, 60), r.uniform(0, 360))); P.append(o)
    for k in range(8):
        q = r.uniform(0.031, 0.037); at = drop(q, (0.022, w / 2 - 0.026 - q)); n = 18; ring = []
        for j in range(13):
            t = math.pi * j / 12; ring.append([V((-math.cos(t) * q * 1.32, math.sin(t) * math.cos(a) * q * 0.98 + 1e-4 * math.cos(a), math.sin(t) * math.sin(a) * q * 0.86 + 1e-4 * math.sin(a))) for a in (2 * math.pi * i / n for i in range(n))])
        ring = [[p * (1 + bump((p.x + k, p.y, p.z), 0.045, 0.10) + bump((p.x, p.y + k, p.z), 0.022, 0.025)) for p in s] for s in ring]; o = outward(loft(ring, "skin-potato", "potato", angle=80, shift=(r.random(), 0))); put(o, at, (r.uniform(-20, 20), r.uniform(-25, 25), r.uniform(0, 360))); P.append(o)
    return P


THINGS.update({
    "pantry-shelves-white": lambda n: shelves(0.918, DEEP, SHELF_TOPS, "pantry-shelves"), "cans-food": cans, "jars-glass": jars, "spice-jars": spices, "bottles-oil-vinegar": bottles, "pasta-bags": bags, "basket-wire": wire,
    "basket-woven-roots": lambda n: center(together(n, basket(n, contents=roots))),
})
