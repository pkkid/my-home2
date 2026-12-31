"""Low gas fire table: a paneled bronze body, a flat rim, a steel pan with lava rock, and a straight steel burner. The burner is its own object, ready for a flame. The knob is on the end that faces the gas bottle."""
from bl.common import *
from metalbox import *

W, D, H = 0.475, 0.275, 0.60; RIM = 0.100


def build():
    p = body(W - 0.055, D - 0.045, 0.016, H - 0.034)
    p.append(hoop("rim", [(0.0, H - 0.0300), (0.0, H - 0.0030), (0.0009, H - 0.0009), (0.0030, H), (RIM - 0.0030, H), (RIM - 0.0009, H - 0.0009), (RIM, H - 0.0030), (RIM, H - 0.0300), (RIM - 0.002, H - 0.0300), (RIM - 0.002, H - 0.0040), (0.002, H - 0.0040), (0.002, H - 0.0300)], W, D, 0.007, BRONZE, corner=5))
    p.append(hoop("under", [(0.050, H - 0.036), (0.050, H - 0.0042), (0.092, H - 0.0042), (0.092, H - 0.036)], W, D, 0.004, BRONZE))
    # steel pan: a folded lip on the rim, walls, and a floor
    ow, od = W - RIM, D - RIM; steel = "steel-brushed"
    p.append(hoop("lip", [(-0.0090, H + 0.0000), (-0.0088, H + 0.0011), (-0.0080, H + 0.0014), (0.0012, H + 0.0014), (0.0020, H + 0.0006), (0.0030, H - 0.0700), (0.0018, H - 0.0700), (0.0008, H - 0.0002)], ow, od, 0.006, steel, corner=5))
    r = random.Random(4); nx, ny = 46, 20; G = [[(-(ow - 0.0025) + 2 * (ow - 0.0025) * i / nx, -(od - 0.0025) + 2 * (od - 0.0025) * j / ny, H - 0.037 + 0.010 * noise.noise(Vector((i * 0.55, j * 0.55, 3))) + r.uniform(0, 0.003)) for i in range(nx + 1)] for j in range(ny + 1)]
    bm = bmesh.new(); V = [[bm.verts.new(q) for q in row] for row in G]
    for a, b in zip(V, V[1:]):
        for i in range(nx): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bed = finish("bed", bm, "stone-lava-dark", "shell", 60, hard=False); world_uv(bed)
    # rocks, packed as closely as they fall. Only the halves that can be seen are kept
    spots, rocks = [], []
    for k in range(9000):
        s = r.uniform(0.030, 0.052) if k < 1100 else r.uniform(0.018, 0.028); x, y = r.uniform(-ow + s / 2 + 0.004, ow - s / 2 - 0.004), r.uniform(-od + s / 2 + 0.004, od - s / 2 - 0.004)
        if abs(y) < 0.014 + s / 2 and abs(x) < 0.300: continue
        if any((x - a) ** 2 + (y - b) ** 2 < (0.405 * (s + c)) ** 2 for a, b, c in spots): continue
        spots.append((x, y, s))
    for k, (x, y, s) in enumerate(spots):
        z = H - 0.034 + r.uniform(-0.004, 0.006); o = stone("rock", (0, 0, 0), (s * r.uniform(0.95, 1.2), s * r.uniform(0.85, 1.05), s * r.uniform(0.75, 1.0)), "stone-lava-dark", k, detail=2, rough=0.42, spin=0)
        o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(r.uniform(-0.5, 0.5), 4, "X")); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < z - s * 0.20], context="FACES"); bm.to_mesh(o.data); bm.free(); rocks.append(o)
    # controls on the right end: knob with a pointer, push button for the spark
    x = W - 0.055 - 0.0070; zc = 0.44; p.append(place(prism("plate", [(0, 0.056, 0.030, 0.006), (0.0010, 0.056, 0.030, 0.006), (0.0016, 0.0554, 0.0294, 0.0055)], "metal-black-powder"), (x, 0, zc), (1, 0, 0))); knobs = []
    knobs.append(place(turned("knob", [(0.0060, 0.0), (0.0060, 0.0050), (0.0195, 0.0052), (0.0205, 0.0062), (0.0190, 0.0210), (0.0178, 0.0224), (0, 0.0226)], "plastic-black-satin", 32), (x + 0.0012, -0.026, zc), (1, 0, 0)))
    knobs.append(box("pointer", (x + 0.0236, -0.0268, zc + 0.003), (x + 0.0243, -0.0252, zc + 0.0165), "enamel-white-outdoor", 0.0003))
    knobs.append(place(turned("collar", [(0.0125, 0), (0.0125, 0.0030), (0.0115, 0.0040), (0.0088, 0.0040), (0.0088, 0.0024)], "metal-chrome-brushed", 28), (x + 0.0012, 0.028, zc), (1, 0, 0))); knobs.append(place(turned("button", [(0.0086, 0.0020), (0.0086, 0.0068), (0.0074, 0.0080), (0, 0.0084)], "plastic-black-satin", 24), (x + 0.0012, 0.028, zc), (1, 0, 0)))
    p.append(place(turned("fitting", [(0.013, -0.002), (0.013, 0.004), (0.0085, 0.0045), (0.0085, 0.012), (0, 0.012)], "metal-brass-satin", 6), (x, 0.10, 0.130), (1, 0, 0)))
    fuse("table", p + [bed]); fuse("rocks", rocks); fuse("controls", knobs)
    # burner: a steel pipe with two rows of ports and the lighter at one end
    z = H - 0.0160; b = [rod("pipe", [(-0.295, 0, z), (-0.2935, 0, z), (0.2935, 0, z), (0.295, 0, z)], [0.0095, 0.0110, 0.0110, 0.0095], steel, 20)]; world_uv(b[0])
    for i in range(30):
        for a in (-0.42, 0.42): u = Vector((0, math.sin(a), math.cos(a))); b.append(place(turned("port", [(0.0013, 0.0), (0, 0.00012)], "plastic-black-matte", 8), Vector((-0.2755 + i * 0.019 + (0.0095 if a > 0 else 0), 0, z)) + u * 0.01092, u))
    for x in (-0.19, 0.19): b.append(ribbon("strap", [(x, -0.030, z - 0.012), (x, -0.0165, z - 0.011), (x, -0.0125, z), (x, -0.0085, z + 0.0085), (x, 0, z + 0.0122), (x, 0.0085, z + 0.0085), (x, 0.0125, z), (x, 0.0165, z - 0.011), (x, 0.030, z - 0.012)], 0.014, 0.0012, steel, bevel=0.0003))
    b += [rod("spark", [(0.232, 0.021, z - 0.035), (0.232, 0.021, z + 0.004), (0.226, 0.014, z + 0.0125)], 0.0012, "metal-chrome-brushed", 8), rod("insulator", [(0.232, 0.021, z - 0.035), (0.232, 0.021, z - 0.006)], 0.0034, "enamel-white-outdoor", 12)]
    fuse("burner", b)
    # a stand-in for the flames that only the light bakes see (web/src/engine/fire.ts draws the real ones)
    for k in range(6): x = -0.245 + k * 0.098; tall = (0.13, 0.19, 0.16, 0.21, 0.15, 0.12)[k]; f = lathe(f"flame-{k}", [(0, 0), (0.030, tall * 0.10), (0.036, tall * 0.30), (0.020, tall * 0.65), (0, tall)], "ember-gas", segments=10, role="light"); f.data.transform(Matrix.Translation((x, 0, H - 0.002)) @ Matrix.Diagonal((1, 0.5, 1, 1)))
