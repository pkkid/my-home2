"""A desktop laser engraver in a case of clear acrylic: wood base, black rails and corner plates with screws, a gray frame at half height that carries the
gantry, a round exhaust grille, three black hinges and a T-handle on the lid, and two latches at the front."""
from bl.common import *
from famkit import *

X, Y, B, H = 0.3215, 0.349, 0.016, 0.2915; T = 0.004; GLASS, EDGE, K, G = "glass-clear", "glass-edge-clear", "plastic-black-satin", "metal-paint-gray"


EDGES = []


def dot(at, toward, r=0.0042): return place(lathe("screw", [(r, 0), (r * 0.95, 0.0010), (r * 0.6, 0.0019), (0, 0.0021)], "metal-aluminum-satin", segments=8), at, toward)


def flat(pts, t, mat=K, edge=0.0005): return slab("plate", pts, 0, t, mat, edge=edge, steps=1)


def stand(o, at, u, v):
    """Lays a flat part (its x along u, its y along v) somewhere in space."""
    u, v = Vector(u), Vector(v); m = Matrix((u, v, u.cross(v))).transposed().to_4x4(); m.translation = at; o.data.transform(m); o.data.update(); return o


def pane(lo, hi, thin):
    """A clear sheet, one face that looks outward, with polished edges that catch the light."""
    a, b = [i for i in range(3) if i != thin]; e = 0.0009; far = sum((lo[thin], hi[thin])) > 0; q = (lo, hi)[far][thin]; c = []
    for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): p = [0, 0, 0]; p[thin] = q; p[a] = (lo, hi)[u][a]; p[b] = (lo, hi)[v][b]; c.append(p)
    n = (Vector(c[1]) - Vector(c[0])).cross(Vector(c[3]) - Vector(c[0]))[thin]; me = bpy.data.meshes.new("pane"); me.from_pydata(c if (n > 0) == far else c[::-1], [], [(0, 1, 2, 3)]); out = [add("pane", me, GLASS, role="glass")]; world_uv(out[0])
    for i, j in ((a, b), (b, a)):
        for end in (0, 1): l, h = list(lo), list(hi); c = (lo, hi)[end][i]; l[i], h[i] = (c, c + 0.0003) if end else (c - 0.0003, c); l[thin] += e * 0.4; h[thin] -= e * 0.4; out.append(box("edge", l, h, EDGE, bevel=0))
    EDGES.extend(out[1:]); return out[:1]


def beam(lo, hi, along, groove=True):
    """Aluminum profile with a groove along its faces."""
    p = [box("beam", lo, hi, "metal-aluminum-extruded", bevel=0.0012)]
    if groove:
        a = "xyz".index(along); lo, hi = Vector(lo), Vector(hi); m = (lo + hi) / 2
        for n in range(3):
            if n == a: continue
            c = 3 - a - n
            for s in (0, 1): l, h = lo.copy(), hi.copy(); l[c], h[c] = m[c] - 0.0028, m[c] + 0.0028; l[a] += 0.001; h[a] -= 0.001; q = (lo, hi)[s][n]; l[n], h[n] = q - 0.0003, q + 0.0003; p.append(box("groove", l, h, "rubber-black", bevel=0))
    return p


def build():
    parts = [board("base", (-X, -Y, 0), (X, Y, B), "wood-pine-pale", "x", seed=4, bevel=0.0012)]; clear = []; z0, z1, zs = B, H, 0.112
    # ---- clear case: the front is split, its upper part belongs to the lid
    x, y = X - 0.008, Y - 0.008
    clear += pane((-x, -y, zs + 0.0012), (x, -y + T, z1), 1) + pane((-x, -y, z0), (x, -y + T, zs), 1) + pane((-x, y - T, z0), (x, y, z1), 1)
    for s in (-1, 1): a, b = sorted((s * x, s * (x - T))); clear += pane((a, -y + T + 0.0005, z0), (b, y - T - 0.0005, z1), 0)
    clear += pane((-x, -y, z1 + 0.0005), (x, y - 0.078, z1 + T + 0.0005), 2) + pane((-x, y - 0.076, z1 + 0.0005), (x, y, z1 + T + 0.0005), 2)
    # ---- black angle rails on the base, plates at the corners
    for s in (-1, 1):
        parts.append(box("rail", (-x + 0.05, s * (y + 0.0004), z0), (x - 0.05, s * (y + 0.0030), z0 + 0.026), K, bevel=0.0006)); parts.append(box("rail", (s * (x + 0.0004), -y + 0.05, z0), (s * (x + 0.0030), y - 0.05, z0 + 0.026), K, bevel=0.0006))
        for q in (-1, 1):
            low = rounded([(0, 0), (0.052, 0), (0.052, 0.014), (0.036, 0.040), (0, 0.040)], 0.004, 2); top = rounded([(0, 0), (0.052, 0), (0, -0.052)], 0.005, 2)
            for u, at, n in (((-s, 0, 0), (s * (x + 0.002), q * (y + 0.0002), 0), (0, q, 0)), ((0, -q, 0), (s * (x + 0.0002), q * (y + 0.002), 0), (s, 0, 0))):
                for shape, zz, spots in ((low, z0, ((0.012, 0.012), (0.034, 0.012), (0.012, 0.030))), (top, z1 + T, ((0.011, -0.010), (0.031, -0.010), (0.011, -0.031)))):
                    o = flat(shape, 0.0024); V = Vector((0, 0, 1)); U = Vector(u); flip = U.cross(V).dot(Vector(n)) < 0; p = Vector(at) + V * zz; o = stand(o, p + (Vector(n) * 0.0024 if flip else Vector()), u, (0, 0, 1)); parts.append(o)
                    for a, b in spots: parts.append(dot(p + U * a + V * b + Vector(n) * 0.0024, n, 0.0036))
    # ---- the gray frame of the machine
    fx, fy, f0, f1 = x - 0.010, y - 0.012, 0.128, 0.178; w, t = 0.052, 0.0022
    for s in (-1, 1):
        parts.append(box("frame", (-fx, s * fy, f0), (fx, s * (fy - t), f1), G, bevel=0.0008)); parts.append(box("frame", (-fx, s * fy, f1 - t), (fx, s * (fy - w), f1), G, bevel=0.0008)); parts.append(box("frame", (s * fx, -fy, f0), (s * (fx - t), fy, f1), G, bevel=0.0008)); parts.append(box("frame", (s * fx, -fy + w - 0.001, f1 - t), (s * (fx - 0.040), fy - w + 0.001, f1), G, bevel=0.0008))
        for a in (0.012, 0.030):
            for b in (0.012, 0.038):
                for q in (-1, 1): parts.append(place(lathe("bolt", [(0.0028, 0), (0.0024, 0.0008), (0, 0.0009)], "metal-black-powder", segments=8), (q * (fx - a), s * fy, f0 + b), (0, s, 0))); parts.append(place(lathe("bolt", [(0.0028, 0), (0.0024, 0.0008), (0, 0.0009)], "metal-black-powder", segments=8), (s * fx, q * (fy - a), f0 + b), (s, 0, 0)))
        for q in (-1, 1): parts.append(box("leg", (s * (fx - 0.004), q * (fy - 0.004), z0), (s * (fx - 0.034), q * (fy - 0.034), f0 + 0.004), "metal-black-powder", bevel=0.0012)); parts.append(place(lathe("foot", [(0.015, 0), (0.016, 0.002), (0.016, 0.005), (0.013, 0.006)], "rubber-black", segments=16), (s * (fx - 0.019), q * (fy - 0.019), z0)))
    # ---- gantry: two rails front to back, a bridge between them, belts, a motor, the laser head
    r = fx - 0.056; gy, gz = 0.105, f1 + 0.014
    for s in (-1, 1):
        parts += beam((s * r - 0.010, -fy + w - 0.004, f1 - 0.022), (s * r + 0.010, fy - w + 0.004, f1 - 0.002), "y")
        parts.append(box("car", (s * r - 0.014, gy - 0.032, f1 - 0.001), (s * r + 0.014, gy + 0.032, f1 + 0.005), K, bevel=0.0012)); parts.append(box("belt", (s * (r - 0.0135), -fy + w, f1 - 0.014), (s * (r - 0.0125), fy - w, f1 - 0.008), "rubber-black", bevel=0))
        for q in (-1, 1): parts.append(place(lathe("wheel", [(0.006, -0.004), (0.0095, -0.0035), (0.0095, 0.0035), (0.006, 0.004), (0, 0.004)], "plastic-graphite", segments=16), (s * (r + 0.015), gy + q * 0.021, f1 - 0.010), (s, 0, 0)))
    parts += beam((-r - 0.012, gy - 0.010, f1 + 0.005), (r + 0.012, gy + 0.010, f1 + 0.025), "x"); parts.append(box("belt", (-r, gy - 0.0135, f1 + 0.012), (r, gy - 0.0125, f1 + 0.018), "rubber-black", bevel=0))
    parts.append(box("motor", (r - 0.021, gy + 0.012, f1 + 0.006), (r + 0.021, gy + 0.048, f1 + 0.046), "metal-black-powder", bevel=0.003)); parts.append(box("motor-end", (r - 0.0205, gy + 0.045, f1 + 0.0065), (r + 0.0205, gy + 0.050, f1 + 0.0455), "metal-aluminum-satin", bevel=0.003))
    hx = -0.055; parts.append(box("plate", (hx - 0.026, gy - 0.020, f1 - 0.030), (hx + 0.026, gy - 0.0145, f1 + 0.040), "metal-black-powder", bevel=0.001)); parts.append(box("head", (hx - 0.021, gy - 0.062, f1 - 0.036), (hx + 0.021, gy - 0.020, f1 + 0.052), "metal-aluminum-satin", bevel=0.0016))
    for i in range(9): parts.append(box("fin", (hx - 0.0225, gy - 0.0640, f1 - 0.030 + i * 0.0078), (hx + 0.0225, gy - 0.0215, f1 - 0.0268 + i * 0.0078), "plastic-black-matte", bevel=0.0004))
    parts.append(box("fan", (hx - 0.021, gy - 0.062, f1 + 0.052), (hx + 0.021, gy - 0.020, f1 + 0.063), K, bevel=0.0018)); parts.append(place(lathe("hub", [(0.0175, 0), (0.0175, 0.0005), (0.0070, 0.0006), (0.0070, 0.0014), (0, 0.0016)], "rubber-black", segments=24), (hx, gy - 0.041, f1 + 0.063)))
    parts.append(place(lathe("nozzle", [(0.0135, 0), (0.0135, 0.006), (0.0095, 0.012), (0.0052, 0.024), (0.0040, 0.024), (0, 0.021)], "metal-brass", segments=20), (hx, gy - 0.041, f1 - 0.036), (0, 0, -1))); parts.append(box("shield", (hx - 0.024, gy - 0.0655, f1 - 0.064), (hx + 0.024, gy - 0.0635, f1 - 0.028), "glass-orange", bevel=0.0006))
    chain = round_corners([(hx + 0.03, gy + 0.018, f1 + 0.034), (0.155, gy + 0.018, f1 + 0.034), (0.155, gy + 0.018, f1 + 0.062), (hx - 0.012, gy + 0.018, f1 + 0.062), (hx - 0.012, gy - 0.030, f1 + 0.066)], 0.014, 4); parts.append(bar("chain", chain, 0.012, 0.008, "plastic-black-matte", across=(0, 1, 0.02), r=0.0015, corner=1))
    parts.append(box("box", (-fx + 0.030, fy - w - 0.082, f1 - 0.026), (-fx + 0.135, fy - w + 0.002, f1 + 0.004), "metal-black-powder", bevel=0.002))
    # ---- exhaust grille on the side by the window: square plate, round louvres
    c = Vector((-x - 0.0005, 0.262, 0.240)); q = [(0.047 * a, 0.047 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; parts.append(stand(flat(rounded(q, 0.007, 3), 0.004), c, (0, -1, 0), (0, 0, 1))); parts.append(place(turned("ring", [(0.0425, 0), (0.0425, 0.011), (0.0415, 0.013), (0.0385, 0.013), (0.0375, 0.011), (0.0375, 0.0045), (0, 0.0045)], K, segments=36), c - Vector((0.003, 0, 0)), (-1, 0, 0)))
    for i in range(6):
        d = -0.030 + i * 0.012; h = math.sqrt(0.0372 ** 2 - d * d); o = box("louvre", (-0.0055, -h, -0.0008), (0.0055, h, 0.0008), "plastic-graphite", bevel=0.0003); o.data.transform(Matrix.Translation(c + Vector((-0.0105, d, 0))) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(38), 4, "Y")); parts.append(o)
    for a in (-1, 1):
        for b in (-1, 1): parts.append(dot(c + Vector((-0.004, a * 0.040, b * 0.040)), (-1, 0, 0), 0.0030))
    # ---- lid: three butterfly hinges, a T-handle and a knob; two latches at the front
    zt = z1 + T + 0.0005
    for hx in (-0.215, 0.0, 0.215):
        yh = y - 0.077; bow = [(-0.024, 0.0095), (-0.009, 0.0060), (0.009, 0.0060), (0.024, 0.0095), (0.024, -0.0095), (0.009, -0.0060), (-0.009, -0.0060), (-0.024, -0.0095)]; o = flat(rounded([(b, a) for a, b in bow][::-1], 0.003, 2), 0.0030); o.data.transform(Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Translation((0, 0, 0))); shift(o, (hx, yh, zt)); parts.append(o)
        parts.append(rod("pin", [(hx - 0.0085, yh, zt + 0.0032), (hx + 0.0085, yh, zt + 0.0032)], 0.0029, K, segments=10))
        for a in (-1, 1): parts.append(dot((hx + a * 0.017, yh + 0.001, zt + 0.003), (0, 0, 1), 0.0028))
    hx, hy = 0.150, -0.245; parts.append(place(turned("stem", [(0.0095, 0), (0.0095, 0.002), (0.0050, 0.004), (0.0044, 0.012)], K, segments=16), (hx, hy, zt))); parts.append(rod("grip", [(hx - 0.0270, hy, zt + 0.0105), (hx - 0.0262, hy, zt + 0.0105), (hx - 0.012, hy, zt + 0.0108), (hx + 0.012, hy, zt + 0.0108), (hx + 0.0262, hy, zt + 0.0105), (hx + 0.0270, hy, zt + 0.0105)], [0.0025, 0.0042, 0.0046, 0.0046, 0.0042, 0.0025], K, segments=12))
    parts.append(place(turned("knob", [(0.0060, 0), (0.0060, 0.003), (0.0125, 0.0045), (0.0135, 0.007), (0.0125, 0.0105), (0, 0.0115)], K, segments=20), (hx + 0.052, hy + 0.012, zt)))
    for lx in (-0.170, 0.170):
        yy = -y - 0.0004; parts.append(box("latch", (lx - 0.018, yy - 0.0055, zs - 0.024), (lx + 0.018, yy, zs - 0.003), K, bevel=0.0016)); parts.append(box("latch", (lx - 0.015, yy - 0.0050, zs + 0.004), (lx + 0.015, yy, zs + 0.017), K, bevel=0.0016)); parts.append(box("lever", (lx - 0.011, yy - 0.0095, zs - 0.029), (lx + 0.011, yy - 0.0045, zs + 0.012), "plastic-graphite", bevel=0.0018)); parts.append(rod("pin", [(lx - 0.0165, yy - 0.0055, zs - 0.010), (lx + 0.0165, yy - 0.0055, zs - 0.010)], 0.0024, "metal-aluminum-satin", segments=8))
    fuse("engraver", parts + EDGES); fuse("case", clear)
