"""Gas grill, closed and clean, with a lid that opens over cast grates: an enameled lid between two cast ends, a sloped control panel with three knobs, folding side shelves, and a cabinet on two wheels and two casters. The wheels are on the right as seen from the front. No maker's marks."""
from bl.common import *
from porchkit import *

PAINT, LID, CAST, STEEL = "metal-black-powder", "enamel-black-porcelain", "iron-black-satin", "steel-brushed"


def lid_line(grow=0.0):
    """Side view of the lid, from the front edge over the top to the back edge."""
    P = bend([(-0.262, 0.898), (-0.268, 0.945), (-0.262, 1.000), (-0.236, 1.062), (-0.186, 1.115), (-0.115, 1.150), (-0.030, 1.167), (0.060, 1.164), (0.140, 1.138), (0.203, 1.088), (0.240, 1.020), (0.254, 0.950), (0.256, 0.898)], 3); c = Vector((-0.005, 0.898)); out = []
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; t = (b - a).normalized(); n = Vector((-t.y, t.x)); out.append(p + n * grow)
    out[0].y = out[-1].y = 0.898; return [tuple(p) for p in out]


def build():
    w = 0.288; p, m = [], []                                               # half width of the lid's middle part
    # lid: enameled sheet between cast ends that stand 5 mm proud of it
    line = lid_line(); inner = lid_line(-0.004); mid = extrude("lid", line + inner[::-1], 2 * w, LID, axis="x", at=-w, bevel=0.0); lid = [mid]
    for s in (-1, 1):
        x0, x1 = sorted((s * w, s * (w + 0.030))); lid.append(extrude("end", lid_line(0.0055), x1 - x0, CAST, axis="x", at=x0, bevel=0.0045, segments=3)); lid.append(slab("lip", [(-0.2745, 0.894), (-0.2745, 0.908), (-0.262, 0.914), (0.250, 0.914), (0.2625, 0.908), (0.2625, 0.894)], *sorted((s * (w + 0.024), s * (w + 0.036))), CAST, (0, 1, 0), 1, bevel=0.002))
    lid.append(slab("brow", [(-0.2745, 0.8945), (-0.2765, 0.8965), (-0.2765, 0.9060), (-0.2735, 0.9100), (-0.2660, 0.9130), (-0.2640, 0.8945)], -w + 0.0005, w - 0.0005, LID, (1, 0, 0), 2, bevel=0.0008))
    # handle: a steel tube on two cast arms
    hy, hz = -0.305, 0.972
    lid.append(place(turned("grip", [(0, 0), (0.0110, 0), (0.0122, 0.0012), (0.0122, 0.4588), (0.0110, 0.46), (0, 0.46)], STEEL, 24), (-0.23, hy, hz), (1, 0, 0)))
    for s in (-1, 1): lid.append(slab("arm", [(-0.262, hz - 0.030), (-0.286, hz - 0.020), (hy - 0.010, hz - 0.013), (hy - 0.0170, hz - 0.002), (hy - 0.0135, hz + 0.0115), (hy + 0.002, hz + 0.0170), (-0.280, hz + 0.016), (-0.258, hz + 0.020)], *sorted((s * 0.205, s * 0.223)), CAST, (0, 1, 0), 3, bevel=0.003))
    # thermometer: steel bezel, white face with marks and a needle, no figures
    a, b = Vector((0, -0.2485, 1.031)), Vector((0, -0.2620, 1.000)); n = Vector((0, -(a.z - b.z), -(b.y - a.y) * -1)).normalized(); n = Vector((0, -0.918, 0.396)); at = Vector((0, -0.2475, 1.0340)); g = []
    g.append(turned("bezel", [(0.0300, -0.006), (0.0380, -0.004), (0.0385, 0.004), (0.0372, 0.0070), (0.0345, 0.0078), (0.0328, 0.0060), (0.0326, 0.0030)], "metal-chrome-brushed", 48)); g.append(turned("face", [(0.0330, 0.0032), (0, 0.0032)], "enamel-white-outdoor", 48))
    for k in range(25):
        q = math.radians(-135 + 270 * k / 24); big = k % 4 == 0; o = box("mark", (-0.0006 if big else -0.0003, 0.0235 if big else 0.0262, 0.0033), (0.0006 if big else 0.0003, 0.0296, 0.0036), "plastic-black-matte", 0); g.append(place(o, spin=q))
    red = extrude("zone", [(0.0215 * math.cos(q), 0.0215 * math.sin(q)) for q in [math.radians(90 - 135 + i * 9) for i in range(9)]] + [(0.0190 * math.cos(q), 0.0190 * math.sin(q)) for q in [math.radians(90 - 135 + i * 9) for i in range(8, -1, -1)]], 0.0003, "cloth-canvas-coral", axis="z", at=0.0033); g.append(red)
    nd = extrude("needle", [(-0.0011, -0.0065), (0.0011, -0.0065), (0.0003, 0.0250), (-0.0003, 0.0250)], 0.0005, "plastic-black-matte", axis="z", at=0.0040); g += [place(nd, spin=math.radians(135)), turned("hub", [(0.0030, 0.0033), (0.0030, 0.0050), (0.0022, 0.0056), (0, 0.0056)], "plastic-black-satin", 16)]
    glass = turned("glass", [(0.0329, 0.0062), (0, 0.0062)], "glass-clear", 40, role="glass")
    M = Matrix.Translation(at) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4()
    # to_track_quat keeps +Y up for a direction that faces the visitor, so the marks open downward
    turn_all(g + [glass], M); lid += g; top = fuse("lid", lid); glass.name = "gauge-glass"
    # cook box: a cast tub, open at the top, with burners, steel bars that keep the fat off them, and two cast grates
    tub = [(-0.262, 0.893), (-0.250, 0.780), (-0.190, 0.722), (0.180, 0.722), (0.245, 0.780), (0.255, 0.893)]; hollow = [(0.249, 0.893), (0.239, 0.783), (0.177, 0.728), (-0.187, 0.728), (-0.244, 0.783), (-0.256, 0.893)]
    p.append(extrude("firebox", tub + hollow, 0.600, CAST, axis="x", at=-0.300, bevel=0.0))
    for s in (-1, 1): p.append(slab("wall", [(-0.2615, 0.8925), (0.2545, 0.8925), (0.2445, 0.7805), (0.1795, 0.7225), (-0.1895, 0.7225), (-0.2495, 0.7805)], *sorted((s * 0.300, s * 0.292)), CAST, (1, 0, 0), 5, bevel=0.0015))
    inside = [rod("burner", [(x, -0.225, 0.800), (x, -0.224, 0.800), (x, 0.214, 0.800), (x, 0.215, 0.800)], [0.010, 0.0125, 0.0125, 0.010], STEEL, 14) for x in (-0.185, 0.0, 0.185)]
    for x in (-0.240, -0.120, 0.0, 0.120, 0.240): inside.append(slab("bar", [(x - 0.034, 0.818), (x, 0.846), (x + 0.034, 0.818), (x + 0.0325, 0.8165), (x, 0.8435), (x - 0.0325, 0.8165)], -0.232, 0.222, STEEL, (0, 1, 0), 4, bevel=0.0, axis="y"))
    grate = []
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.002, s * 0.288)); n = 14
        for k in range(n): x = x0 + 0.005 + (x1 - x0 - 0.010) * k / (n - 1); grate.append(box("bar", (x - 0.0042, -0.243, 0.8695), (x + 0.0042, 0.235, 0.8830), CAST, 0.0016))
        for y in (-0.240, -0.004, 0.232): grate.append(box("cross", (x0, y - 0.0045, 0.8655), (x1, y + 0.0045, 0.8760), CAST, 0.0012))
    fuse("inside", inside); fuse("grates", grate)
    # control panel
    P0, P1 = Vector((0, -0.292, 0.755)), Vector((0, -0.268, 0.880)); p.append(slab("panel", [(-0.292, 0.752), (-0.270, 0.8855), (-0.235, 0.8885), (-0.235, 0.742), (-0.286, 0.742)], -0.318, 0.318, STEEL, (1, 0, 0), 6, bevel=0.004, segments=3)); pn = Vector((0, -0.9866, 0.1625))
    for x in (-0.17, 0.0, 0.17):
        c = Vector((x, -0.2815, 0.8160)); k = [turned("ring", [(0.0300, -0.001), (0.0300, 0.0016), (0.0285, 0.0026), (0.0245, 0.0026)], "metal-chrome-brushed", 40), turned("knob", [(0.0245, 0.0), (0.0245, 0.0100), (0.0232, 0.0120), (0.0205, 0.0128), (0.0195, 0.0290), (0.0180, 0.0312), (0, 0.0316)], "plastic-black-satin", 36), box("pointer", (-0.0009, 0.006, 0.0312), (0.0009, 0.0172, 0.0320), "enamel-white-outdoor", 0.0002)]
        for j in range(12): q = 2 * math.pi * (j + 0.5) / 12; k.append(rod("rib", [(0.0205 * math.cos(q), 0.0205 * math.sin(q), 0.0120), (0.0196 * math.cos(q), 0.0196 * math.sin(q), 0.0290)], 0.0015, "plastic-black-satin", 6))
        m += turn_all(k, Matrix.Translation(c) @ pn.to_track_quat("Z", "Y").to_matrix().to_4x4())
    m.append(place(turned("igniter", [(0.0105, 0), (0.0105, 0.002), (0.0080, 0.0026), (0.0080, 0.0060), (0.0070, 0.0072), (0, 0.0074)], "plastic-black-satin", 24), (0.262, -0.2815, 0.8160), pn)); fuse("knobs", m)
    # cabinet
    cw, cy0, cy1 = 0.302, -0.235, 0.250; q = [box("cabinet", (-cw, cy0, 0.128), (cw, cy1, 0.7425), PAINT, 0.006), box("base", (-cw - 0.006, cy0 - 0.018, 0.104), (cw + 0.006, cy1 + 0.004, 0.128), PAINT, 0.005)]
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.0018, s * (cw - 0.002))); q.append(box("door", (x0, cy0 - 0.0185, 0.1310), (x1, cy0 - 0.0005, 0.7350), PAINT, 0.004)); h = s * 0.034
        q.append(rod("pull", bend([(h, cy0 - 0.018, 0.500), (h, cy0 - 0.034, 0.5000), (h, cy0 - 0.0405, 0.507), (h, cy0 - 0.0410, 0.560), (h, cy0 - 0.0410, 0.620), (h, cy0 - 0.0405, 0.673), (h, cy0 - 0.034, 0.680), (h, cy0 - 0.018, 0.680)], 2), 0.0052, STEEL, 12))
    # side shelves on brackets, with a rail and three hooks along the front
    for s in (-1, 1):
        x0, x1 = 0.3225, 0.560; f = lambda a, b: tuple(sorted((s * a, s * b)))
        a = f(x0, x1); q.append(box("shelf", (a[0], -0.232, 0.8620), (a[1], 0.228, 0.8860), STEEL, 0.004)); a = f(x0 + 0.004, x1 - 0.004); q.append(box("tray", (a[0], -0.228, 0.838), (a[1], 0.224, 0.8625), PAINT, 0.003))
        for y in (-0.18, 0.17): q.append(slab("bracket", [(s * 0.300, 0.700), (s * 0.300, 0.840), (s * 0.485, 0.840), (s * 0.485, 0.828), (s * 0.326, 0.700)], y, y + 0.006, PAINT, (1, 0, 0), 7, bevel=0.001, axis="y"))
        for k in range(3): x = s * (x0 + 0.055 + k * 0.064); q.append(rod("hook", bend([(x, -0.226, 0.852), (x, -0.243, 0.851), (x, -0.246, 0.836), (x, -0.253, 0.826), (x, -0.262, 0.833)], 3), 0.0019, STEEL, 8))
    # wheels on an axle at the right, casters at the left
    q.append(rod("axle", [(0.215, cy0 + 0.020, 0.090), (0.215, cy1 + 0.032, 0.090)], 0.006, STEEL, 12))
    def wheel(R, wide, y, x, z):
        k = [turned("tire", [(R * 0.80, -wide / 2), (R - 0.006, -wide / 2), (R - 0.0015, -wide / 2 + 0.0025), (R, -wide / 2 + 0.007), (R, wide / 2 - 0.007), (R - 0.0015, wide / 2 - 0.0025), (R - 0.006, wide / 2), (R * 0.80, wide / 2), (R * 0.80, -wide / 2)], "rubber-black", 44), turned("hub", [(R * 0.80, -wide * 0.30), (R * 0.72, -wide * 0.42), (R * 0.70, -wide * 0.10), (R * 0.30, -wide * 0.02), (R * 0.27, -wide * 0.50), (R * 0.10, -wide * 0.58), (0, -wide * 0.60)], "plastic-black-satin", 36), turned("back", [(0, wide * 0.44), (R * 0.27, wide * 0.44), (R * 0.30, wide * 0.10), (R * 0.70, wide * 0.10), (R * 0.72, wide * 0.42), (R * 0.80, wide * 0.30)], "plastic-black-satin", 36), turned("cap", [(0.011, -wide * 0.56), (0.011, -wide * 0.56 - 0.004), (0.008, -wide * 0.56 - 0.007), (0, -wide * 0.56 - 0.008)], "metal-chrome-brushed", 20)]
        for j in range(8): e = 2 * math.pi * j / 8; o = box("spoke", (R * 0.24, -0.0045, -wide * 0.36), (R * 0.74, 0.0045, 0), "plastic-black-satin", 0.0012); k.append(place(o, spin=e))
        return turn_all(k, Matrix.Translation((x, y, z)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))      # the hub's face looks to -Y
    for y in (cy0 - 0.004, cy1 + 0.020): q += wheel(0.090, 0.034, y, 0.255, 0.090) if y < 0 else turn_all(wheel(0.090, 0.034, -y, -0.255, 0.090), Matrix.Rotation(math.pi, 4, "Z"))
    for y in (cy0 + 0.035, cy1 - 0.045):
        x = -0.262; q += [turned("disc", [(0.0, 0.0), (0.021, 0.0), (0.022, 0.001), (0.022, 0.004), (0.010, 0.006), (0.008, 0.024), (0, 0.024)], "metal-chrome-brushed", 20)]; q[-1] = place(q[-1], (x, y, 0.081)); r = 0.033
        for d in (-1, 1): q.append(place(turned("caster", [(0, -0.008), (r - 0.003, -0.008), (r, -0.005), (r, 0.005), (r - 0.003, 0.008), (0, 0.008)], "plastic-black-satin", 28), (x - 0.012, y + d * 0.0125, r), (0, 1, 0)))
        q.append(slab("fork", [(x - 0.022, 0.046), (x - 0.012, 0.024), (x - 0.002, 0.030), (x + 0.012, 0.084), (x - 0.018, 0.084)], y - 0.0040, y + 0.0040, PAINT, (0, 0, 1), 9, bevel=0.001, axis="y"))
    for s in (-1, 1): q.append(box("hinge", (s * 0.235 - 0.022, 0.252, 0.880), (s * 0.235 + 0.022, 0.292, 0.912), CAST, 0.003)); q.append(rod("pin", [(s * 0.235 - 0.030, 0.277, 0.899), (s * 0.235 + 0.030, 0.277, 0.899)], 0.005, STEEL, 12))
    fuse("cart", p + q)
    # stretched a little toward the depth measured over the cover. Wheels turn around that direction and stay round
    turn_all([o for o in bpy.data.objects if o.type == "MESH"], Matrix.Translation((0, 0.0131, 0)) @ Matrix.Diagonal((1, 1.05, 1.005, 1)))
    # the lid turns around the pins at the back
    h = Vector((0, 0.277 * 1.05 + 0.0131, 0.899 * 1.005))
    for o in (top, glass): o.data.transform(Matrix.Translation(-h)); o.location = h
