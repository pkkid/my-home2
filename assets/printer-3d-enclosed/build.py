"""An enclosed 3D printer: a gray shell with large round corners, a glass front door in a black border, a small screen on a hinge at the top left corner,
and the machine inside: heated bed on three screws, rods, belts, and the print head. Everything is off."""
from bl.common import *
from famkit import *

X, Y0, Y1, H = 0.195, -0.176, 0.170, 0.448; G, K, D, S = "plastic-gray-shell", "plastic-black-satin", "plastic-black-matte", "metal-aluminum-satin"
DX0, DX1, DZ0, DZ1 = -0.172, 0.158, 0.040, 0.388                # the glass door


def bent(name, mat, outline, z0, z1, thick, edge=0.0):
    """An upright wall that follows an outline: outside, top and bottom edge, inside."""
    n = len(outline); V = [Vector(p) for p in outline]; N = []
    for i in range(n): a, b = (V[i] - V[i - 1]).normalized(), (V[(i + 1) % n] - V[i]).normalized(); m = Vector((a.y + b.y, -a.x - b.x)); N.append(m / max(0.4, 1 + a.dot(b)))
    prof = [(thick, z0), (edge, z0), (0, z0 + edge), (0, z1 - edge), (edge * 0.3, z1 - edge * 0.3), (edge, z1), (thick, z1)] if edge else [(thick, z0), (0, z0), (0, z1), (thick, z1)]
    bm = bmesh.new(); R = [[bm.verts.new((p.x - q.x * d, p.y - q.y * d, z)) for p, q in zip(V, N)] for d, z in prof]
    for a, b in zip(R, R[1:] + R[:1]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); harden(o, 35); world_uv(o); return o


def build():
    out = rounded([(-X, Y0), (X, Y0), (X, Y1), (-X, Y1)], [0.038, 0.038, 0.020, 0.020], 8); parts = []
    shell_ = bent("shell", G, out, 0.012, H, 0.0050, 0.0022); cut(shell_, (DX0, Y0 - 0.02, DZ0), (DX1, Y0 + 0.030, DZ1)); harden(shell_, 35); world_uv(shell_); parts.append(shell_)
    parts.append(slab("floor", rounded([(-X + 0.003, Y0 + 0.003), (X - 0.003, Y0 + 0.003), (X - 0.003, Y1 - 0.003), (-X + 0.003, Y1 - 0.003)], 0.03, 5), 0.013, 0.034, D, edge=0.002, steps=1)); parts.append(slab("roof", rounded([(-X + 0.004, Y0 + 0.004), (X - 0.004, Y0 + 0.004), (X - 0.004, Y1 - 0.004), (-X + 0.004, Y1 - 0.004)], 0.034, 6), H - 0.030, H - 0.0035, K, edge=0.002, steps=2))
    parts.append(slab("lid", rounded([(-X + 0.013, Y0 + 0.030), (X - 0.013, Y0 + 0.030), (X - 0.013, Y1 - 0.008), (-X + 0.013, Y1 - 0.008)], 0.020, 5), H - 0.004, 0.4598, "display-black-glass", edge=0.0022, steps=2)); parts.append(box("grip", (-0.045, Y0 + 0.0285, H - 0.0036), (0.045, Y0 + 0.0335, H + 0.0060), D, bevel=0.0015))
    for x in (-1, 1):
        for y in (Y0 + 0.045, Y1 - 0.045): parts.append(place(lathe("foot", [(0.017, 0), (0.018, 0.0015), (0.018, 0.014)], "rubber-black", segments=20), (x * 0.150, y, 0)))
    # ---- room inside: dark walls, a light bar that is off
    ix, ya, yb = 0.176, Y0 + 0.006, 0.138
    for s in (-1, 1): parts.append(box("wall", (s * ix, ya + 0.032, 0.034), (s * (ix + 0.002), yb, H - 0.03), D, bevel=0)); parts.append(box("rib", (s * (ix - 0.006), ya + 0.09, 0.034), (s * ix, ya + 0.098, H - 0.03), D, bevel=0.001))
    parts.append(box("wall", (-ix, yb, 0.034), (ix, yb + 0.002, H - 0.03), D, bevel=0)); parts.append(box("light", (-ix + 0.004, ya + 0.060, H - 0.075), (-ix + 0.012, ya + 0.230, H - 0.066), "plastic-white", bevel=0.001))
    for i in range(9): parts.append(box("slat", (-0.050, yb - 0.0015, 0.300 + i * 0.007), (0.050, yb, 0.3035 + i * 0.007), "plastic-graphite", bevel=0))
    # ---- bed on a frame, three lead screws and two rods
    bz = 0.166; by = -0.012; parts.append(slab("sheet", rounded([(-0.128, by - 0.128), (0.128, by - 0.128), (0.128, by + 0.128), (-0.128, by + 0.128)], 0.004, 2), bz, bz + 0.0012, "metal-bronze-satin", edge=0.0003, steps=1)); parts.append(box("tab", (-0.030, by - 0.136, bz), (0.030, by - 0.126, bz + 0.0012), "metal-bronze-satin", bevel=0.0003)); parts.append(box("bed", (-0.130, by - 0.129, bz - 0.0075), (0.130, by + 0.130, bz - 0.0003), S, bevel=0.001))
    parts.append(box("arm", (-0.150, by + 0.040, bz - 0.022), (0.150, by + 0.066, bz - 0.0078), K, bevel=0.002)); parts.append(box("arm", (-0.018, by - 0.120, bz - 0.020), (0.018, by + 0.045, bz - 0.0078), K, bevel=0.002)); parts.append(box("tray", (-0.110, -0.13, 0.034), (0.110, 0.10, 0.0385), "plastic-graphite", bevel=0.002))
    for x, y in ((-0.148, by + 0.053), (0.148, by + 0.053), (0.0, 0.126)): parts.append(rod("screw", [(x, y, 0.034), (x, y, H - 0.032)], 0.0040, "steel-brushed", segments=10)); parts.append(place(lathe("nut", [(0.0105, 0), (0.0105, 0.004), (0.0062, 0.004), (0.0062, 0.014), (0.004, 0.014)], "metal-brass", segments=14), (x, y, bz - 0.024)))
    # ---- top gantry: side rails, cross rails, belts, pulleys, head
    gz, gy = 0.352, 0.020
    for s in (-1, 1):
        parts.append(rod("rail", [(s * 0.158, ya + 0.034, gz), (s * 0.158, yb, gz)], 0.0040, "metal-chrome-polished", segments=10)); parts.append(box("block", (s * 0.170, gy - 0.026, gz - 0.012), (s * 0.146, gy + 0.026, gz + 0.013), K, bevel=0.003))
        for z in (gz + 0.012, gz + 0.022): parts.append(box("belt", (s * 0.1495, ya + 0.040, z), (s * 0.1505, yb - 0.012, z + 0.006), "rubber-black", bevel=0))
        for y in (ya + 0.042, yb - 0.014): parts.append(place(lathe("pulley", [(0.0085, 0), (0.0085, 0.002), (0.0066, 0.002), (0.0066, 0.010), (0.0085, 0.010), (0.0085, 0.012), (0, 0.012)], S, segments=14), (s * 0.158, y, gz + 0.010)))
        parts.append(rod("cross", [(-0.150, gy + s * 0.012, gz), (0.150, gy + s * 0.012, gz)], 0.0038, "metal-chrome-polished", segments=10))
    hx = 0.052; parts.append(box("carriage", (hx - 0.030, gy - 0.028, gz - 0.017), (hx + 0.030, gy + 0.026, gz + 0.020), K, bevel=0.003)); parts.append(slab("cover", rounded([(hx - 0.031, gy - 0.066), (hx + 0.031, gy - 0.066), (hx + 0.031, gy - 0.026), (hx - 0.031, gy - 0.026)], [0.014, 0.014, 0.002, 0.002], 5), gz - 0.046, gz + 0.044, G, edge=0.003, steps=2))
    parts.append(place(lathe("ring", [(0.0145, 0), (0.0145, 0.001), (0.0125, 0.0014), (0.0125, 0.0006), (0, 0.0006)], K, segments=20), (hx, gy - 0.066, gz + 0.004), (0, -1, 0)))
    for a in range(5): q = 2 * math.pi * a / 5; o = box("vane", (0.0025, -0.0012, 0), (0.0120, 0.0012, 0.0009), D, bevel=0); o.data.transform(Matrix.Translation((hx, gy - 0.0665, gz + 0.004)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(q, 4, "Z")); parts.append(o)
    parts.append(box("duct", (hx - 0.022, gy - 0.060, gz - 0.066), (hx + 0.022, gy - 0.034, gz - 0.044), K, bevel=0.004)); parts.append(place(lathe("nozzle", [(0.0062, 0), (0.0062, 0.005), (0.0012, 0.010), (0, 0.010)], "metal-brass", segments=12), (hx, gy - 0.020, gz - 0.058), (0, 0, -1))); parts.append(box("heater", (hx - 0.009, gy - 0.030, gz - 0.059), (hx + 0.009, gy - 0.010, gz - 0.044), S, bevel=0.0012))
    tube = [(hx, gy + 0.005, gz + 0.020), (hx, gy + 0.012, gz + 0.045), (hx - 0.03, gy + 0.05, gz + 0.056), (hx - 0.09, gy + 0.085, gz + 0.050), (-0.10, yb - 0.010, gz + 0.020), (-0.12, yb, gz - 0.01)]; parts.append(rod("tube", smooth_line(tube, 18), 0.0021, "plastic-ivory-gloss", segments=6)); parts.append(rod("cable", smooth_line([(p[0] + 0.004, p[1] + 0.008, p[2] - 0.003) for p in tube], 18), 0.0034, "rubber-black", segments=6))
    # ---- door: black printed border on the glass, a small satin grip at the right
    y = Y0 + 0.0012; b = 0.013
    for lo, hi in (((DX0 + 0.001, DZ0 + 0.001), (DX1 - 0.001, DZ0 + b)), ((DX0 + 0.001, DZ1 - b), (DX1 - 0.001, DZ1 - 0.001)), ((DX0 + 0.001, DZ0 + b), (DX0 + b, DZ1 - b)), ((DX1 - b, DZ0 + b), (DX1 - 0.001, DZ1 - b))): parts.append(box("border", (lo[0], y, lo[1]), (hi[0], y + 0.0040, hi[1]), "display-black-glass", bevel=0))
    grip = slab("handle", rounded([(-0.0105, -0.0042), (0.0105, -0.0042), (0.0105, 0.0042), (-0.0105, 0.0042)], 0.0040, 4), 0, 0.0060, "metal-aluminum-satin", edge=0.0015, steps=2); stand = Matrix.Translation((DX1 - 0.0125, y + 0.0005, 0.205)) @ Matrix.Rotation(math.radians(90), 4, "X"); grip.data.transform(stand); parts.append(grip)
    for z in (DZ0 + 0.03, DZ1 - 0.03): parts.append(rod("hinge", [(DX0 - 0.0035, y - 0.0005, z - 0.016), (DX0 - 0.0035, y - 0.0005, z + 0.016)], 0.0032, K, segments=10))
    me = bpy.data.meshes.new("door"); q = [(DX0 + b, y + 0.0002, DZ0 + b), (DX1 - b, y + 0.0002, DZ0 + b), (DX1 - b, y + 0.0002, DZ1 - b), (DX0 + b, y + 0.0002, DZ1 - b)]; me.from_pydata(q, [], [(0, 1, 2, 3)]); g = add("door", me, "glass-clear", role="glass"); world_uv(g)
    # ---- screen at the top left corner, leaning back on its hinge
    s = [slab("case", rounded([(-0.0375, -0.036), (0.0375, -0.036), (0.0375, 0.036), (-0.0375, 0.036)], 0.006, 4), 0, 0.0095, "plastic-graphite", edge=0.0014, steps=2), box("face", (-0.0350, -0.0290, 0.0092), (0.0350, 0.0335, 0.0100), "display-black-glass", bevel=0.0003)]; M = Matrix.Translation((-0.152, Y0 - 0.004, 0.4315)) @ Matrix.Rotation(math.radians(52), 4, "X") @ Matrix.Rotation(math.radians(-5), 4, "Z")
    for o in s: o.data.transform(M); parts.append(o)
    parts.append(rod("hinge", [(-0.128, Y0 + 0.010, 0.4420), (-0.104, Y0 + 0.010, 0.4420)], 0.0052, D, segments=12)); parts.append(box("arm", (-0.127, Y0 - 0.002, 0.4300), (-0.117, Y0 + 0.012, 0.4440), D, bevel=0.002)); parts.append(place(lathe("button", [(0.0085, 0), (0.0085, 0.0012), (0.0074, 0.0018), (0, 0.0018)], "metal-aluminum-satin", segments=18), (-0.088, Y0 + 0.016, H - 0.0036)))
    # ---- back
    parts.append(box("panel", (-0.120, Y1 - 0.001, 0.05), (0.120, Y1 + 0.0010, 0.30), K, bevel=0.0008)); parts.append(box("socket", (0.075, Y1, 0.065), (0.103, Y1 + 0.0016, 0.090), D, bevel=0.0004))
    for i in range(10): parts.append(box("vent", (-0.10, Y1 + 0.0002, 0.150 + i * 0.011), (0.02, Y1 + 0.0013, 0.1555 + i * 0.011), "rubber-black", bevel=0))
    for o in (fuse("printer", parts), g): o.data.transform(Matrix.Translation((0, 0.0195, 0)))
