"""The TV's own program: a balloon flight over green hills that loops without a seam. Everything is made here, nothing is copied.

    media/tv-loop/make.sh [--still frame]      writes build/pack/tv/loop.mp4
"""
import bpy, bmesh, math, pathlib, random, sys
import numpy as np
from mathutils import Matrix, Vector, noise

ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT / "build/tv/frames"; OUT.mkdir(parents=True, exist_ok=True)
FPS, SECONDS, L, W = 30, 24, 240.0, 150.0                      # the land repeats every L meters, and the camera flies exactly that far
N = FPS * SECONDS; rnd = random.Random(4)
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene


def mat(name, color, rough=0.8, two=None):
    m = bpy.data.materials.new(name); p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Roughness"].default_value = rough; lin = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04 else c / 12.92 for c in (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))]
    p.inputs["Base Color"].default_value = (*lin, 1); return m


def wave(x, y, scale, seed):
    """Noise that repeats along y every L meters: it is read on a circle."""
    a = y / L * 2 * math.pi; r = L / (2 * math.pi) / scale; return noise.noise(Vector((x / scale + seed, r * math.cos(a) + seed * 2, r * math.sin(a))))


def river(y): return 11 * math.sin(y / L * 2 * math.pi) + 6 * math.sin(y / L * 4 * math.pi + 1)
def ground(x, y):
    d = abs(x - river(y)); far = min(1, max(0, (d - 7) / 40)); hills = 11 * wave(x, y, 42, 3) + 4 * wave(x, y, 17, 9) + 5
    return far * far * (3 - 2 * far) * max(hills, 0.4) + min(max((d - 5.0) * 0.35, -0.9), 0.35) + (abs(x) / W) ** 2 * 26


nx, ny = 560, 900; vs = [(x, y, ground(x, y)) for j in range(ny + 1) for i in range(nx + 1) for x, y in [(-W + 2 * W * i / nx, L * j / ny)]]
fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
me = bpy.data.meshes.new("land"); me.from_pydata(vs, [], fs); me.polygons.foreach_set("use_smooth", [True] * len(fs))
TONE = {k: [((int(c[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5)] for k, c in dict(meadow="#86a83e", grass="#5d8f36", wheat="#dbb751", bank="#d2bb8c", lavender="#8a6fb0").items()}
def field(x, y):                                              # a patchwork that also repeats
    d = abs(x - river(y)); cell = (math.floor((x + 7 * math.sin(y / L * 6 * math.pi)) / 22), math.floor((y / L * 11 + 0.35 * math.sin(x / 9)) % 11)); h = random.Random(cell[0] * 31 + cell[1] * 977).random()
    return "bank" if d < 6.3 else "meadow" if d < 16 or abs(x) > 85 else "wheat" if h > 0.80 else "lavender" if h > 0.70 else "grass" if h > 0.35 else "meadow"
col = me.color_attributes.new("tone", "FLOAT_COLOR", "POINT"); col.data.foreach_set("color", [c for x, y, z in vs for k in [0.92 + 0.16 * noise.noise(Vector((x * 0.6, 0.3, y * 0.6)))] for c in (*[v * k for v in TONE[field(x, y)]], 1)])
m = mat("land", "#5d8f36", 0.95); n = m.node_tree.nodes.new("ShaderNodeVertexColor"); n.layer_name = "tone"; m.node_tree.links.new(n.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]); me.materials.append(m)
land = [bpy.data.objects.new(f"land-{k}", me) for k in range(-1, 3)]
for k, o in zip(range(-1, 3), land): scene.collection.objects.link(o); o.location.y = k * L

bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1); w = bpy.data.meshes.new("water"); bm.to_mesh(w); bm.free(); water = mat("water", "#2f7fa0", 0.08); w.materials.append(water); o = bpy.data.objects.new("water", w); o.scale = (45, 2 * L, 1); o.location = (0, L, -0.25); scene.collection.objects.link(o)


def blob(bm, at, r, squash, seed, mi):
    n = len(bm.verts); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(at) @ Matrix.Diagonal((1, 1, squash, 1))); bm.verts.ensure_lookup_table()
    for v in bm.verts[n:]: v.co += (v.co - Vector(at)).normalized() * noise.noise(v.co * 1.9 / r + Vector((seed, 0, 0))) * r * 0.34
    for f in bm.faces:
        if f.verts[0].index >= n or f.verts[0].index < 0: f.material_index = mi; f.smooth = True


def tree(kind, seed):
    bm = bmesh.new(); r = random.Random(seed); bmesh.ops.create_cone(bm, segments=7, radius1=0.16, radius2=0.09, depth=1.6, matrix=Matrix.Translation((0, 0, 0.8)))
    if kind == "round":
        for _ in range(5): blob(bm, (r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), r.uniform(1.8, 3.1)), r.uniform(0.75, 1.1), 0.9, r.random() * 9, 1)
    else:
        for k in range(4): bmesh.ops.create_cone(bm, segments=11, radius1=1.05 - k * 0.22, radius2=0.12, depth=1.5, matrix=Matrix.Translation((0, 0, 1.6 + k * 0.8)))
        for f in bm.faces:
            if f.calc_center_median().z > 0.95 and f.calc_center_median().length > 0: f.material_index = 1 if f.calc_center_median().z > 1.0 else 0
    m = bpy.data.meshes.new(f"tree-{kind}"); bm.to_mesh(m); bm.free(); m.materials.append(bark); m.materials.append({"round": leaf[seed % 3], "cone": fir}[kind]); return m


bark = mat("bark", "#6a4a34"); leaf = [mat("leaf-a", "#4f8a2f"), mat("leaf-b", "#6d9a35"), mat("leaf-c", "#e2a3b4")]; fir = mat("fir", "#2f6240"); trees = [tree("round", k) for k in range(6)] + [tree("cone", 20 + k) for k in range(3)]
for _ in range(1500):
    x, y = rnd.uniform(-125, 125), rnd.uniform(0, L); d = abs(x - river(y))
    if d < 7.5 or (wave(x, y, 23, 17) < 0.02 and rnd.random() < 0.93): continue
    me = trees[rnd.randrange(6)] if rnd.random() < 0.72 and abs(x) < 95 else trees[6 + rnd.randrange(3)]; s = rnd.uniform(0.8, 1.6) * (1.2 if abs(x) > 60 else 1); turn = rnd.uniform(0, 6.28)
    for k in range(-1, 3): o = bpy.data.objects.new("tree", me); o.location = (x, y + k * L, ground(x, y) - 0.1); o.scale = (s, s, s * rnd.uniform(0.95, 1.05) if k == -1 else s); o.rotation_euler.z = turn; scene.collection.objects.link(o)

# A small village by the water
walls, roof = mat("wall", "#f0e6d2"), [mat("roof-a", "#b4512f"), mat("roof-b", "#8f4a3a")]
for k in range(13):
    y = 95 + rnd.uniform(-22, 22); x = river(y) + rnd.choice((-1, 1)) * rnd.uniform(10, 24); a, b, h = rnd.uniform(1.6, 2.4), rnd.uniform(2.2, 3.4), rnd.uniform(1.9, 2.8); bm = bmesh.new(); q = [bm.verts.new(p) for p in [(-a, -b, -1), (a, -b, -1), (a, b, -1), (-a, b, -1), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h), (0, -b, h + a), (0, b, h + a)]]
    for f in ((0, 1, 5, 8, 4), (2, 3, 7, 9, 6), (1, 2, 6, 5), (3, 0, 4, 7)): bm.faces.new([q[i] for i in f])
    for s in (-1, 1): e = [bm.verts.new(p) for p in [(s * (a + 0.35), -b - 0.35, h - 0.35), (s * (a + 0.35), b + 0.35, h - 0.35), (0, b + 0.35, h + a + 0.05), (0, -b - 0.35, h + a + 0.05)]]; f = bm.faces.new(e); f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); m = bpy.data.meshes.new("house"); bm.to_mesh(m); bm.free(); m.materials.append(walls); m.materials.append(roof[k % 2]); turn = rnd.uniform(-0.6, 0.6)
    for t in range(-1, 3): o = bpy.data.objects.new("house", m); o.location = (x, y + t * L, ground(x, y)); o.rotation_euler.z = turn; scene.collection.objects.link(o)


# Balloons
def balloon(colors, gores=16):
    prof = [(0.45, 0.0), (0.9, 0.8), (1.9, 2.3), (2.75, 3.9), (3.05, 5.3), (2.75, 6.6), (1.95, 7.6), (0.95, 8.15), (0.0, 8.3)]; bm = bmesh.new(); seg = gores * 4; rings = []
    pts = []
    for i in range(33):                                       # smooth curve through the profile
        t = i / 32 * (len(prof) - 1); k = min(int(t), len(prof) - 2); u = t - k; P = [prof[max(k - 1, 0)], prof[k], prof[k + 1], prof[min(k + 2, len(prof) - 1)]]; pts.append(tuple(0.5 * (2 * P[1][c] + (P[2][c] - P[0][c]) * u + (2 * P[0][c] - 5 * P[1][c] + 4 * P[2][c] - P[3][c]) * u * u + (3 * P[1][c] - P[0][c] - 3 * P[2][c] + P[3][c]) * u ** 3) for c in (0, 1)))
    for r, z in pts: rings.append([bm.verts.new((max(r, 0.01) * (1 + 0.035 * abs(math.sin(gores * a / 2))) * math.cos(a), max(r, 0.01) * (1 + 0.035 * abs(math.sin(gores * a / 2))) * math.sin(a), z + 2.2)) for a in (2 * math.pi * s / seg for s in range(seg))])
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for s in range(seg): f = bm.faces.new((a[s], a[(s + 1) % seg], b[(s + 1) % seg], b[s])); f.smooth = True; f.material_index = (s // 4) % len(colors) if not 14 <= i <= 17 else len(colors)
    n = len(colors) + 1; c = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, 0, 0.45)) @ Matrix.Diagonal((0.95, 0.95, 0.85, 1)))
    for v in c["verts"]:
        for f in v.link_faces: f.material_index = n
    for a in range(4): q = math.pi / 4 + a * math.pi / 2; bmesh.ops.create_cone(bm, segments=5, radius1=0.02, radius2=0.02, depth=1.4, matrix=Matrix.Translation((0.44 * math.cos(q), 0.44 * math.sin(q), 1.5)))
    m = bpy.data.meshes.new("balloon"); bm.to_mesh(m); bm.free()
    for k, c in enumerate([*colors, "#f4ead2", "#7a4e2c"]): m.materials.append(mat(f"b{colors[0]}{k}", c, 0.45))
    return bpy.data.objects.new("balloon", m)


sets = [("#d8322b", "#f2b632"), ("#1f6fb5", "#f4f1e6"), ("#ec7a1c", "#f7d254", "#c22a52"), ("#2f9e74", "#f6e7b4"), ("#7a3fa0", "#ef8fb0"), ("#e8453c", "#2b59a8", "#f3efe2")]
paths = [(-9, 34, 15, 1.0, 0.0), (13, 52, 21, 1.15, 1.3), (-26, 78, 25, 1.2, 2.2), (30, 88, 15, 1.1, 3.4), (3, 112, 33, 1.3, 4.1), (-48, 126, 38, 1.4, 5.0)]
flock = [(balloon(c), *p) for c, p in zip(sets, paths)]
for o, *_ in flock: scene.collection.objects.link(o)

sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 4.2; sun.color = (1.0, 0.83, 0.62); sun.angle = 0.02; so = bpy.data.objects.new("sun", sun); so.rotation_euler = (math.radians(62), 0, math.radians(-58)); scene.collection.objects.link(so)
w = bpy.data.worlds.new("sky"); scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; ramp, co, sep = nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(co.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs[2], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0]); e = ramp.color_ramp.elements; e[0].position, e[0].color = 0.0, (1.0, 0.72, 0.48, 1); e[1].position, e[1].color = 0.42, (0.16, 0.36, 0.74, 1); q = e.new(0.14); q.color = (0.62, 0.72, 0.86, 1); bg.inputs[1].default_value = 0.95
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.lens = 27; cam.data.clip_end = 700; scene.collection.objects.link(cam); scene.camera = cam


def pose(f):
    t = f / N; a = 2 * math.pi * t; y = L * t; x = 4.5 * math.sin(a) + 0.4 * river(y); cam.location = (x, y, 17.5 + 3.5 * math.sin(a + 1)); cam.rotation_euler = (math.radians(86.5 + 2 * math.sin(a * 2)), math.radians(2.2 * math.sin(a + 0.5)), math.radians(5 * math.sin(a + 2)))
    for o, bx, by, bz, s, ph in flock: o.location = (bx + 2.5 * math.sin(a + ph), y + by + 9 * math.sin(a + ph * 2), bz - 3.5 + 2.2 * math.sin(a * 2 + ph)); o.scale = (s, s, s); o.rotation_euler = (0.03 * math.sin(a * 3 + ph), 0.03 * math.cos(a * 2 + ph), a * (1 if ph < 2.5 else -1) + ph)


scene.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
scene.cycles.device = "GPU"; scene.cycles.samples = 40; scene.cycles.use_denoising = True; scene.cycles.denoiser = "OPTIX"; scene.cycles.max_bounces = 4; scene.render.use_persistent_data = True
scene.render.use_motion_blur = False; scene.render.resolution_x, scene.render.resolution_y = 1280, 720; scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"; scene.view_settings.exposure = 0.35; scene.render.image_settings.file_format = "PNG"
# Morning haze: far things fade into the color of the sky.
w.mist_settings.start, w.mist_settings.depth, w.mist_settings.falloff = 70, 420, "LINEAR"
for m in list(bpy.data.materials):
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket; cd, mr, em, mx = (nt.nodes.new(f"ShaderNode{k}") for k in ("CameraData", "MapRange", "Emission", "MixShader"))
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Max"].default_value = 60, 420, 0.86; em.inputs[0].default_value = (0.93, 0.74, 0.60, 1); em.inputs[1].default_value = 0.92; nt.links.new(cd.outputs["View Distance"], mr.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
frames = [int(a) for a in args] or [f for f in range(N) if not (OUT / f"{f:04d}.png").exists()][:90]      # in short runs, so that others get a turn at the graphics card
for f in frames:
    pose(f); scene.render.filepath = str(OUT / f"{f:04d}.png"); bpy.ops.render.render(write_still=True)
