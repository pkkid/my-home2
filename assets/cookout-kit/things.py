"""The things themselves. Each has a small build.py in a folder of its own."""
from cookkit import *


def burger():
    """Ready to eat, and with one to four bites out of it. The bites come from the near left, where the mouth is."""
    bites = [((-0.030, -0.052, 0.030), 0.029), ((0.012, -0.050, 0.030), 0.027), ((-0.050, -0.012, 0.030), 0.030), ((-0.012, -0.016, 0.030), 0.033)]
    for k in range(5):
        for look, mat in (("", "food-patty-cooked"), ("burnt-", "food-patty-burnt")):
            parts = [bun_low(), bun_top(z=0.0315, h=0.0285), patty("p", mat, z=0.0142, h=0.0150), cheese("c", 0.0292, True)]
            if k:
                inner = ["food-bun-crumb", "food-bun-crumb", mat, None]; parts = [bite(o, bites[:k], i) for o, i in zip(parts, inner)]
            fuse(f"{look}burger-{k}", parts)


def smore():
    bites = [((-0.030, -0.034, 0.012), 0.024), ((0.008, -0.034, 0.012), 0.024), ((-0.028, 0.004, 0.012), 0.025)]
    for k in range(4):
        for look, mat in (("golden", "food-marshmallow-golden"), ("burnt", "food-marshmallow-burnt")):
            m = marshmallow("m", mat, r=0.0275, h=0.0105, swell=0.10, z=0.0088); parts = [cracker("a", 0), cracker("b", 0.0185), box("c", (-0.026, -0.026, 0.0054), (0.026, 0.026, 0.0092), "food-chocolate", bevel=0.0010, role="dynamic"), m]
            if k: parts = [bite(o, bites[:k], i) for o, i in zip(parts, [None, None, None, "food-marshmallow"])]
            fuse(f"{look}-{k}", parts)


def skewer():
    fuse("stick", stick())
    for k, mat in enumerate(("food-marshmallow", "food-marshmallow-light", "food-marshmallow-golden", "food-marshmallow-burnt")): o = marshmallow(f"marshmallow-{k}", mat, swell=0.03 * k, seed=2); move_(o, (0, 0.618, 0), x=-90)


def spatula():
    """A slim steel turner, held like a dart. The blade is ahead, bent down a little."""
    a = tube("s", [Vector((0, -0.150, 0)), Vector((0, -0.06, 0)), Vector((0, 0.030, 0))], [HANDLE] * 3, "plastic-black-satin", segments=12, role="dynamic"); b = rod("s", [(0, 0.028, 0), (0, 0.120, 0), (0, 0.190, -0.004), (0, 0.232, -0.026), (0, 0.246, -0.032)], [0.0026] * 5, "steel-brushed", segments=10, role="dynamic")
    blade = [box("b", (-0.0375, 0.240, -0.0338), (0.0375, 0.335, -0.0326), "steel-brushed", bevel=0.0004, role="dynamic")]
    for x in (-0.020, 0, 0.020): cut(blade[0], (x - 0.0030, 0.262, -0.05), (x + 0.0030, 0.318, 0.0))
    fuse("spatula", [a, b, *blade])


def grill_patty():
    """What lies on the grate: raw, done below, done, burnt, and the cheese on it before and after it melts."""
    patty("raw", "food-patty-raw"); a = patty("half", "food-patty-cooked", h=0.0085); b = patty("h2", "food-patty-raw", z=0.0080, h=0.0075, r=0.0510); a.name = "a"; fuse("half", [a, b]); patty("done", "food-patty-cooked"); patty("burnt", "food-patty-burnt"); cheese("cheese-flat", 0.0160, False); cheese("cheese-soft", 0.0156, True)


def tray():
    """A wooden serving tray for three packages. Both ends are 24 mm thick grips. Origin: the middle of the underside."""
    W, D = 0.46, 0.30; w, d = W / 2, D / 2; p = [board("base", (-w + 0.03, -d + 0.008, 0.003), (w - 0.03, d - 0.008, 0.011), "wood-walnut", "x", 3, 0.0012)]
    for s in (-1, 1): p.append(board("side", (-w + 0.028, s * d - (0.012 if s > 0 else 0), 0.0), (w - 0.028, s * d + (0.012 if s < 0 else 0), 0.030), "wood-walnut", "x", 5 + s, 0.0025))
    for s in (-1, 1): a, b = sorted((s * w, s * (w - 0.034))); p.append(board("end", (a, -d, 0), (b, d, 0.024), "wood-walnut", "y", 9 + s, 0.004))
    fuse("tray", p)


def buns():
    """Four rolls in a clear bag, gathered and clipped on the right, where the hand holds it. Origin: the middle of the underside."""
    parts = []
    for k, (x, y) in enumerate(((-0.095, -0.052), (0.008, -0.050), (-0.094, 0.052), (0.009, 0.053))): parts += [move_(bun_low(seg=24), (x, y, 0.003), z=k * 70), move_(bun_top(z=0.0165, seg=24, seeds=True), (x, y, 0.003), z=k * 70)]
    fuse("rolls", parts)
    # the bag: rounded over the rolls, narrowing to a flat gathered neck
    n, m = 30, 28; rows = []
    for i in range(n + 1):
        t = i / n; x = -0.153 + 0.323 * t; k = min(1, t / 0.07) ** 0.5 * (1 if t < 0.66 else 1 - 0.80 * (lambda q: q * q * (3 - 2 * q))(min(1, (t - 0.66) / 0.20))); half = 0.112 * k + 0.002; hi = 0.0525 * (0.35 + 0.65 * min(1, t / 0.07) ** 0.5) * (1 if t < 0.66 else 1 - 0.53 * (lambda q: q * q * (3 - 2 * q))(min(1, (t - 0.66) / 0.2))); row = []
        if t > 0.93: half += (t - 0.93) * 0.25
        for j in range(m):
            a = math.tau * j / m; c, s_ = math.cos(a), math.sin(a); y = half * math.copysign(abs(c) ** 0.55, c); z = hi / 2 + hi / 2 * math.copysign(abs(s_) ** 0.62, s_); f = 0.0022 * noise.noise(Vector((x * 34, y * 34, z * 50))) + (0.0016 * math.sin(a * 9 + 1) if t > 0.80 else 0.0010 * math.sin(a * 5 + t * 30)); row.append((x, y + f * c, max(0.0004, z + f)))
        rows.append(row)
    V = [p for r in rows for p in r]; F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)] + [tuple(range(m))[::-1]]; me = bpy.data.meshes.new("bag"); me.from_pydata(V, [], F); o = add("bag", me, "glass-container", role="glass"); smooth(o, 80); world_uv(o)
    fuse("label", [picture("buns", [(-0.115, -0.070, 0.0545), (0.045, -0.070, 0.0545), (0.045, 0.026, 0.0545), (-0.115, 0.026, 0.0545)], 8, 6, lambda p: p + Vector((0, 0, 0.0012 * noise.noise(p * 40)))), box("clip", (0.128, -0.019, 0.0), (0.136, 0.019, 0.0265), "plastic-blue-satin", bevel=0.0015, role="dynamic")])


def cheese_pack():
    """Ten slices in a flat pack, 24 mm thick."""
    p = [box("s", (-0.046, -0.046, 0.0016 + k * 0.0021), (0.046, 0.046, 0.0016 + k * 0.0021 + 0.0019), "food-cheese-american", bevel=0.0004, role="dynamic") for k in range(10)]; p.append(box("tray", (-0.0505, -0.0505, 0), (0.0505, 0.0505, 0.0220), "food-cheese-american", bevel=0.003, role="dynamic")); p.append(picture("cheese", [(-0.0465, -0.0465, 0.0224), (0.0465, -0.0465, 0.0224), (0.0465, 0.0465, 0.0224), (-0.0465, 0.0465, 0.0224)])); fuse("slices", p[10:])
    [bpy.data.objects.remove(o) for o in p[:10]]; o = box("film", (-0.052, -0.052, 0), (0.052, 0.052, 0.0240), "glass-container", bevel=0.0040, role="glass"); return o


def patties_pack():
    """Four patties side by side in a shallow tray under film."""
    w, d, h = 0.118, 0.118, 0.024; t = 0.004; W = "plastic-black-satin"; p = [box("f", (-w, -d, 0), (w, d, 0.0035), W, bevel=0.0012, role="dynamic")]
    for a, b in (((-w, -d), (w, -d + t)), ((-w, d - t), (w, d)), ((-w, -d + t), (-w + t, d - t)), ((w - t, -d + t), (w, d - t))): p.append(box("wall", (*a, 0.001), (*b, h), W, bevel=0.0014, role="dynamic"))
    for k, (x, y) in enumerate(((-0.0555, -0.0555), (0.0555, -0.0555), (-0.0555, 0.0555), (0.0555, 0.0555))): p.append(move_(patty("p", "food-patty-raw", seed=k + 2, seg=28), (x, y, 0.0038), z=k * 80))
    p.append(picture("patties", [(-0.055, -0.050, h + 0.0004), (0.045, -0.050, h + 0.0004), (0.045, 0.050, h + 0.0004), (-0.055, 0.050, h + 0.0004)])); fuse("pack", p)
    me = bpy.data.meshes.new("film"); e = 0.001; me.from_pydata([(-w + e, -d + e, h - 0.0004), (w - e, -d + e, h - 0.0004), (w - e, d - e, h - 0.0004), (-w + e, d - e, h - 0.0004)], [], [(0, 1, 2, 3)]); add("film", me, "glass-container", role="glass")


def smores_tray():
    """A tidy tray: a bag of marshmallows with a few beside it, a box of graham crackers with two squares on top of each other, and a bar of chocolate with a few pieces broken off. The skewers are things of their own."""
    W, D = 0.40, 0.29; w, d = W / 2, D / 2; p = [board("base", (-w + 0.008, -d + 0.008, 0.002), (w - 0.008, d - 0.008, 0.010), "wood-birch-amber", "x", 3, 0.001)]
    for s in (-1, 1): p.append(board("side", (-w, *sorted((s * d, s * (d - 0.011)))[:1], 0), (w, sorted((s * d, s * (d - 0.011)))[1], 0.028), "wood-birch-amber", "x", 5 + s, 0.002)); a, b = sorted((s * w, s * (w - 0.011))); p.append(board("end", (a, -d + 0.011, 0), (b, d - 0.011, 0.028), "wood-birch-amber", "y", 9 + s, 0.002))
    z = 0.0102; p.append(box("box", (-0.180, 0.010, z), (0.020, 0.130, z + 0.045), "paper-carton-white", bevel=0.0008, role="dynamic")); q = z + 0.0454; p.append(picture("graham", [(-0.1795, 0.0105, q), (0.0195, 0.0105, q), (0.0195, 0.1295, q), (-0.1795, 0.1295, q)])); p.append(picture("graham-side", [(-0.1795, 0.0096, z + 0.0005), (0.0195, 0.0096, z + 0.0005), (0.0195, 0.0096, z + 0.0445), (-0.1795, 0.0096, z + 0.0445)]))
    for k, (x, y, a, h) in enumerate(((-0.140, -0.055, 8, 0), (-0.138, -0.052, -5, 0.0056), (-0.141, -0.056, 14, 0.0112), (-0.070, -0.060, -20, 0))): p.append(move_(cracker("g", 0), (x, y, z + h), z=a))
    # chocolate: the wrapped bar, and a row of squares on the opened end
    c = [box("bar", (0, 0, 0), (0.105, 0.062, 0.0075), "food-chocolate", bevel=0.001, role="dynamic"), box("sleeve", (-0.0005, -0.0008, -0.0002), (0.090, 0.0628, 0.0083), "paper-cover-rust", bevel=0.0012, role="dynamic"), picture("chocolate", [(0.001, 0.001, 0.0086), (0.089, 0.001, 0.0086), (0.089, 0.061, 0.0086), (0.001, 0.061, 0.0086)])]
    for i in range(3): c.append(box("sq", (0.0915, 0.002 + i * 0.0197, 0.0070), (0.1040, 0.0197 + i * 0.0197, 0.0093), "food-chocolate", bevel=0.001, role="dynamic"))
    p += [move_(o, (-0.030, -0.125, z), z=6) for o in c]
    # marshmallows: a soft bag that is open to the front, and four that fell out
    R = random.Random(4); bag = [(x, y, zz) for x in (0.075, 0.107, 0.139, 0.168) for y, zz in ((0.040, 0), (0.073, 0), (0.106, 0), (0.056, 0.027), (0.090, 0.027))]
    for x, y, zz in bag: p.append(move_(marshmallow("m", "food-marshmallow", seed=R.randint(0, 99)), (x + R.uniform(-0.002, 0.002), y + R.uniform(-0.002, 0.002), z + 0.001 + zz + R.uniform(0, 0.002)), z=R.uniform(0, 90)))
    for x, y, a in ((0.110, -0.020, 0), (0.142, -0.046, 1), (0.104, -0.060, 0), (0.150, -0.090, 1)): p.append(move_(marshmallow("m", "food-marshmallow", seed=int(x * 1000)), (x, y, z + (0.0155 if a else 0)), z=a * 40, x=90 * a))
    p.append(picture("marshmallows", [(0.080, 0.034, z + 0.0715), (0.166, 0.034, z + 0.0715), (0.166, 0.092, z + 0.0715), (0.080, 0.092, z + 0.0715)], 4, 4))
    fuse("smores", p)
    n, m = 16, 24; V = []
    for i in range(n + 1):
        t = i / n; y = 0.018 + 0.116 * t; k = 0.86 + 0.14 * math.sin(math.pi * min(1, t * 1.1)) if t < 0.9 else 0.86 - (t - 0.9) * 2.2; hi = 0.068 * (0.90 if t < 0.05 else 1) * (1 if t < 0.8 else 1 - (t - 0.8) * 3.2)
        for j in range(m): a = math.tau * j / m; c_, s_ = math.cos(a), math.sin(a); x = 0.122 + 0.066 * k * math.copysign(abs(c_) ** 0.6, c_); zz = z + 0.0004 + hi / 2 + hi / 2 * math.copysign(abs(s_) ** 0.65, s_); V.append((min(x, w - 0.0125) + 0.0015 * noise.noise(Vector((x * 40, y * 40, zz * 40))), y, max(z + 0.0004, zz + 0.002 * noise.noise(Vector((x * 30, y * 30, zz * 30 + 5))))))
    me = bpy.data.meshes.new("bag"); me.from_pydata(V, [], [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)] + [tuple(n * m + j for j in range(m))]); o = add("bag", me, "glass-container", role="glass"); smooth(o, 80); world_uv(o)
