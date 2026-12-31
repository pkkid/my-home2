"""Ceiling fan on a short stem: dark bronze motor with a pierced band of scrolls, five walnut blades on bronze irons, a light kit with four frosted tulip
shades, and two pull chains. Origin: where the stem meets the ceiling. Everything that turns is one object, `spin`."""
from bl.common import *
import lampkit
from famkit import *

B, WOOD, SPAN = "metal-bronze-dark", "wood-walnut-espresso", 0.655; BZ = -0.262; turn = lambda o, a: (o.data.transform(Matrix.Rotation(a, 4, "Z")), o)[1]


def blade(i):
    """A plywood blade, a little wider toward its tip, with soft corners, tilted by 12 degrees."""
    pts = rounded([(0.172, -0.050), (0.185, -0.055), (SPAN - 0.002, -0.066), (SPAN, 0.066), (0.185, 0.055), (0.172, 0.050)], [0.008, 0.02, 0.030, 0.030, 0.02, 0.008], 6); o = slab("blade", pts, -0.0028, 0.0028, WOOD, edge=0.0010, steps=2, seed=3 + i, role="dynamic"); o.data.transform(Matrix.Translation((0, 0, BZ)) @ Matrix.Rotation(math.radians(-12), 4, "X")); return o


def iron():
    """A cast bracket: a neck from the motor that spreads into a leaf-shaped plate under the blade, with three screws."""
    M = Matrix.Translation((0, 0, BZ - 0.0062)) @ Matrix.Rotation(math.radians(-12), 4, "X"); half = [(0.150, 0.0100), (0.166, 0.0140), (0.182, 0.0300), (0.196, 0.0365), (0.214, 0.0330), (0.232, 0.0210), (0.252, 0.0170), (0.268, 0.0105), (0.276, 0.0)]
    pl = slab("plate", half[:-1] + [half[-1]] + [(x, -y) for x, y in half[-2::-1]], -0.0032, 0.0028, B, edge=0.0014, steps=2, role="dynamic"); pl.data.transform(M); parts = [pl]
    parts.append(bar("neck", [(0.070, 0, BZ - 0.004), (0.096, 0, BZ - 0.004), (0.118, 0, BZ - 0.010), (0.140, 0, BZ - 0.0115), (0.162, 0, BZ - 0.0075)], [0.040, 0.034, 0.024, 0.021, 0.026], [0.0090, 0.0095, 0.0110, 0.0100, 0.0070], B, across=(0, 1, 0), r=0.003, corner=2, ease=0, role="dynamic"))
    for x, y in ((0.200, 0.022), (0.200, -0.022), (0.252, 0.0)): s = lathe("screw", [(0.0046, 0), (0.0042, -0.0014), (0.0024, -0.0024), (0, -0.0026)][::-1], "metal-brass", segments=10, role="dynamic"); s.data.transform(M @ Matrix.Translation((x, y, -0.0032))); parts.append(s)
    return parts


def scroll(k, n, R, z):
    """One S-shaped wire scroll of the pierced band."""
    pts = []
    for t in np.linspace(-1, 1, 15):
        s = 1 if t >= 0 else -1; u = abs(t); q = 3.9 * u ** 1.3; r = 0.0095 * (1 - 0.72 * u); cx, cz = 0.0098, 0.0072
        pts.append((s * (cx - r * math.cos(q) * 1.0 - 0.0003), s * (cz * u ** 0.4 - r * math.sin(q) * 0.92)))
    a0 = 2 * math.pi * k / n; return rod("scroll", [((R) * math.cos(a0 + x / R), R * math.sin(a0 + x / R), z + h) for x, h in pts], 0.0017, "metal-bronze-pewter", segments=4, role="dynamic", caps=False)


def build():
    # ---- parts that stay still
    fixed = [turned("canopy", [(0.0660, 0.0), (0.0675, -0.003), (0.0675, -0.010), (0.0640, -0.014), (0.0620, -0.022), (0.0530, -0.036), (0.0380, -0.047), (0.0240, -0.053), (0.0165, -0.056), (0.0160, -0.062), (0.0112, -0.064)], B, segments=40), turned("stem", [(0.0108, -0.050), (0.0108, -0.128)], B, segments=18)]
    kit = [(0.0560, -0.272), (0.0560, -0.282), (0.0500, -0.286), (0.0470, -0.294), (0.0540, -0.302), (0.0560, -0.312), (0.0560, -0.336), (0.0530, -0.346), (0.0420, -0.358), (0.0260, -0.366), (0.0150, -0.370), (0.0130, -0.376), (0.0150, -0.382), (0.0120, -0.390), (0.0050, -0.396), (0, -0.398)]; fixed.append(turned("kit", kit, B, segments=40, angle=32)); shades = []
    tilt = math.radians(38)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2 + 0.35; c, s = math.cos(a), math.sin(a); d = Vector((c * math.sin(tilt), s * math.sin(tilt), -math.cos(tilt))); at = Vector((c * 0.082, s * 0.082, -0.358)); line = [(c * 0.050, s * 0.050, -0.322), (c * 0.066, s * 0.066, -0.3225), tuple(at - d * 0.030), tuple(at - d * 0.012)]
        fixed.append(rod("arm", smooth_line(line, 8), 0.0072, B, segments=12)); fixed.append(place(turned("cup", [(0, -0.022), (0.0100, -0.022), (0.0150, -0.018), (0.0245, -0.008), (0.0285, -0.002), (0.0290, 0.010), (0.0275, 0.0115), (0.0262, 0.0)], B, segments=28), at, d))
        for q in range(3): z = 2 * math.pi * q / 3; x = d.orthogonal().normalized(); y = d.cross(x); o = x * math.cos(z) + y * math.sin(z); fixed.append(place(lathe("thumb", [(0.0018, 0), (0.0018, 0.004), (0.0036, 0.0045), (0.0036, 0.0085), (0, 0.009)], B, segments=8), at + d * 0.006 + o * 0.0285, o))
        out = smooth_line([(0.0262, 0.002), (0.0265, 0.012), (0.0310, 0.026), (0.0400, 0.045), (0.0470, 0.066), (0.0490, 0.086), (0.0505, 0.104), (0.0560, 0.121), (0.0650, 0.1330)], 11); m = 32; bm = bmesh.new(); V = []
        def flute(r, z, i): t = max(0, z / 0.133); wave = 1 + (0.010 + 0.022 * max(0, (t - 0.72) / 0.28) ** 2) * math.cos(8 * 2 * math.pi * i / m) * t; return (r * wave * math.cos(2 * math.pi * i / m), r * wave * math.sin(2 * math.pi * i / m), z + 0.0030 * max(0, (t - 0.75) / 0.25) ** 2 * math.cos(8 * 2 * math.pi * i / m))
        prof = out + [(r - 0.0024, z + 0.0006) for r, z in out[::-1][:1] + out[-3:0:-2] + out[:1]]
        for r, z in prof: V.append([bm.verts.new(flute(r, z, i)) for i in range(m)])
        for p, q in zip(V, V[1:] + V[:1]):
            for i in range(m): bm.faces.new((p[i], p[(i + 1) % m], q[(i + 1) % m], q[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("shade"); bm.to_mesh(me); bm.free(); sh = add("shade", me, "glass-frosted-white"); smooth(sh, 70); world_uv(sh); shades.append(place(sh, at, d))
        g, base = lampkit.bulb(f"bulb-{k + 1}", at + d * 0.030, d, size=0.72, segments=14); fixed.append(base); fixed.append(place(lathe("socket", [(0, -0.030), (0.0125, -0.030), (0.0135, -0.026), (0.0135, 0), (0.0115, 0.001)], "plastic-white", segments=16), at + d * 0.028, d))
    for a, length, x in ((1.95, 0.115, 0.0535), (-1.2, 0.172, 0.0535)):   # pull chains with bronze fobs
        px, py = x * math.cos(a), x * math.sin(a); z = -0.334; fixed.append(place(lathe("eye", [(0.0030, 0), (0.0030, 0.004), (0, 0.0045)], B, segments=10), (px * 0.98, py * 0.98, z), (math.cos(a), math.sin(a), 0))); px, py = px * 1.09, py * 1.09
        fixed.append(rod("chain", [(px * 0.95, py * 0.95, z)] + [(px, py, z - 0.004 - 0.0036 * i) for i in range(int(length / 0.0036))], [0.0006] + [0.0012 if i % 2 else 0.0007 for i in range(int(length / 0.0036))], "metal-brass", segments=5)); e = z - 0.004 - 0.0036 * (int(length / 0.0036) - 1)
        fixed.append(place(turned("fob", [(0, 0.0), (0.0022, -0.001), (0.0030, -0.005), (0.0024, -0.010), (0.0044, -0.020), (0.0050, -0.040), (0.0044, -0.064), (0.0026, -0.0755), (0, -0.0768)], B, segments=12), (px, py, e)))
    fuse("fan-fixed", fixed); fuse("shades", shades)
    # ---- parts that turn
    motor = [(0.0110, -0.120), (0.0220, -0.121), (0.0260, -0.126), (0.0290, -0.133), (0.0560, -0.138), (0.0880, -0.147), (0.1090, -0.160), (0.1195, -0.174), (0.1225, -0.182), (0.1265, -0.185), (0.1285, -0.189), (0.1265, -0.193), (0.1140, -0.1945), (0.1130, -0.226), (0.1265, -0.2275), (0.1285, -0.2315), (0.1265, -0.2355), (0.1215, -0.238), (0.1160, -0.246), (0.1010, -0.2555), (0.0840, -0.2610), (0.0800, -0.2710), (0.0580, -0.2735)]
    spin = [turned("motor", motor, B, segments=48, angle=32, role="dynamic")] + [scroll(k, 20, 0.1200, -0.2105) for k in range(20)]
    for i in range(5):
        for o in [blade(i)] + iron(): spin.append(turn(o, 2 * math.pi * i / 5 + 0.20))
    fuse("spin", spin)
