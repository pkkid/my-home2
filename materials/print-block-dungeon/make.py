"""The comforter print of bedroom A: our own blocky dungeon adventure. Three heroes of our own run out of a glowing gate, with stone creatures behind them. No title, no game artwork.
Rendered once in Blender.

    flock build/gpu.lock .tools/blender/blender -b --factory-startup -P materials/print-block-dungeon/make.py [-- samples share]
"""
import json, math, pathlib, random, sys
import bmesh, bpy
from mathutils import Matrix, Vector, noise
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT / "pipeline"))
from bl.common import reset, srgb, use_gpu

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; SAMPLES, SHARE = int(A[0]) if A else 160, int(A[1]) if len(A) > 1 else 100
s = reset(); r = random.Random(4); mats = {}; groups = {}


def mat(color, glow=0.0):
    """glow: lights its surroundings, but is printed in its own clear color."""
    k = f"{color}{glow}"
    if k not in mats:
        m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*srgb(color), 1); b.inputs["Roughness"].default_value = 0.85
        if glow: q = nt.nodes.new("ShaderNodeLightPath"); w = nt.nodes.new("ShaderNodeMapRange"); w.inputs["To Min"].default_value = glow; w.inputs["To Max"].default_value = 1.0; nt.links.new(q.outputs["Is Camera Ray"], w.inputs["Value"]); nt.links.new(w.outputs[0], b.inputs["Emission Strength"]); b.inputs["Emission Color"].default_value = (*srgb(color), 1); b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        mats[k] = m
    return mats[k]


def cube(lo, hi, m, M=Matrix()):
    bm = groups.setdefault(m.name, bmesh.new()); lo, hi = Vector(lo), Vector(hi); d = hi - lo; bmesh.ops.create_cube(bm, size=1, matrix=M @ Matrix.Translation((lo + hi) / 2) @ Matrix.Diagonal((*d, 1)))


rot = lambda deg, axis: Matrix.Rotation(math.radians(deg), 4, axis)
GROUND = [mat(c) for c in ("#2a1a2c", "#34202f", "#3d2634", "#22162a", "#47293a")]; WARM = [mat(c) for c in ("#6e2f2a", "#8d3f24", "#5a2430", "#a5521f")]; STONE = [mat(c) for c in ("#4a3f55", "#5a4d63", "#3a3148", "#6a5a6c")]; LAVA = [mat("#ff6a14", 5), mat("#ff8f22", 7), mat("#ffb83a", 9), mat("#f0440f", 4)]; TEAL = [mat("#1fa7a5", 2.5), mat("#3fd0c4", 3.5)]

# floor: steps of blocks, with glowing cracks that run out of the gate
for i in range(-26, 27):
    for j in range(-26, 23):
        n = noise.noise(Vector((i * 0.21, j * 0.21, 3))); crack = min(abs(i - (3.2 * math.sin(j * 0.33) + 9 * k)) for k in (-1, 0, 1)) < (0.55 if j < 14 else 1.1); far = abs(i) > 13; h = round(n * 1.4 + (max(0, abs(i) - 13) * 0.55 if far else 0))
        m = r.choice(LAVA) if crack and not far else r.choice(WARM) if r.random() < 0.16 else r.choice(GROUND); cube((i, j, -4), (i + 0.97, j + 0.97, (h - 0.35 if crack and not far else h + r.choice((0, 0, 0, 0.12)))), m)
cube((-30, -30, -5), (30, 30, -3.9), mat("#1c1420")); cube((-30, 26.2, -5), (30, 27, 40), mat("#1c1420"))
# the back wall with the gate
for i in range(-26, 27):
    for k in range(0, 34):
        inside = abs(i + 0.5) < 6.5 and k < 15 - (abs(i + 0.5) > 4) * 1.5 - (abs(i + 0.5) > 5.5) * 1.5
        if inside: continue
        edge = abs(i + 0.5) < 8.5 and k < 18; y = 20 + round(noise.noise(Vector((i * 0.3, k * 0.3, 9))) * 1.6) - (1.6 if edge else 0); cube((i, y, k), (i + 0.97, y + 6, k + 0.97), r.choice(WARM if edge and r.random() < 0.7 else STONE))
for a, z, m in ((6.5, 15, mat("#ff7a1c", 7)), (5.0, 12, mat("#ff9a2a", 9)), (3.6, 9, mat("#ffc04a", 11)), (2.2, 6, mat("#ffe08a", 13))): cube((-a, 24 - (6.5 - a) * 0.5, 0), (a, 24.4 - (6.5 - a) * 0.5, z), m)
for x in (-9.5, 9.5):                                      # pillars with teal lamps
    for k in range(16): w = 1.7 if k in (0, 1, 13, 14) else 1.25; cube((x - w, 16 - w, k), (x + w, 16 + w, k + 0.96), r.choice(STONE))
    cube((x - 0.8, 13.9, 9), (x + 0.8, 14.9, 11), TEAL[1])


def hero(at, turn, size, skin, top, legs, trim, gear, step=30, lean=10):
    """A figure of plain boxes that runs toward us. Its face looks along -Y."""
    M = Matrix.Translation(at) @ rot(turn, "Z") @ Matrix.Scale(size, 4) @ rot(lean, "X"); S, T, L, R = (mat(c) for c in (skin, top, legs, trim)); dark = mat("#1c1622")
    for sx, sw in ((-1, step), (1, -step)): Q = M @ Matrix.Translation((sx * 0.55, 0, 3)) @ rot(sw, "X"); cube((-0.5, -0.5, -2.2), (0.5, 0.5, 0), L, Q); cube((-0.56, -0.75, -3.0), (0.56, 0.56, -2.1), dark, Q)
    cube((-1.1, -0.6, 3), (1.1, 0.6, 6), T, M); cube((-1.16, -0.68, 3.3), (1.16, 0.68, 3.75), R, M); cube((-0.32, -0.74, 3.25), (0.32, -0.66, 3.8), mat("#e0b050"), M); cube((-1.18, -0.70, 5.1), (1.18, 0.70, 6.05), R, M)
    H = M @ Matrix.Translation((0, -0.1, 6.05)) @ rot(-lean * 0.8, "X"); cube((-1.25, -1.25, 0), (1.25, 1.25, 2.4), S, H)
    for sx in (-1, 1): cube((sx * 0.62 - 0.30, -1.30, 0.95), (sx * 0.62 + 0.30, -1.24, 1.45), mat("#f3efe6"), H); cube((sx * 0.50 - 0.15, -1.33, 0.95), (sx * 0.50 + 0.15, -1.25, 1.45), mat("#20304a"), H); cube((sx * 0.62 - 0.34, -1.33, 1.52), (sx * 0.62 + 0.34, -1.24, 1.72), mat("#3a221c"), H)
    cube((-0.42, -1.30, 0.38), (0.42, -1.24, 0.58), mat("#7a3428"), H); arms = []
    for sx, swing in ((-1, -65), (1, 35)): Q = M @ Matrix.Translation((sx * 1.62, 0, 5.8)) @ rot(swing, "X") @ rot(sx * -10, "Y"); cube((-0.5, -0.5, -1.7), (0.5, 0.5, 0.2), T, Q); cube((-0.46, -0.46, -2.9), (0.46, 0.46, -1.7), S, Q); cube((-0.55, -0.55, -2.3), (0.55, 0.55, -1.75), R, Q); arms.append(Q @ Matrix.Translation((0, 0, -2.6)))
    gear(H, M, arms)


def hood(H, M, arms):                                      # the one in the middle: a teal hood, an orange scarf, a broad glowing blade
    c, d = mat("#1c7f86"), mat("#135a66"); cube((-1.45, -1.05, 1.95), (1.45, 1.45, 2.75), c, H); cube((-1.45, 1.0, -0.2), (1.45, 1.5, 2.0), d, H); cube((-0.9, 0.3, 2.7), (0.9, 1.7, 3.15), d, H); [cube((sx * 1.4 - 0.12, -1.05, 0.1), (sx * 1.4 + 0.12, 1.2, 2.0), c, H) for sx in (-1, 1)]
    for k in range(6): cube((-0.5 + k * 0.10, 0.9 + k * 0.8, -0.5 + 0.35 * math.sin(k * 1.2)), (0.6 + k * 0.10, 1.75 + k * 0.8, -0.05 + 0.35 * math.sin(k * 1.2)), mat("#ff8a2a" if k % 2 else "#e66d1c"), H)
    cube((-1.4, -1.35, -0.45), (1.4, 1.3, 0.05), mat("#f07a22"), H); B = arms[0] @ rot(58, "X") @ rot(-24, "Y"); cube((-0.2, -0.2, -1.4), (0.2, 0.2, 0.5), mat("#5a3420"), B); cube((-0.95, -0.25, 0.5), (0.95, 0.25, 0.9), mat("#e0a53c"), B)
    for k in range(7): w = 0.62 - (k == 6) * 0.3; cube((-w, -0.13, 0.9 + k * 0.85), (w, 0.13, 1.75 + k * 0.85), mat("#ffd27a", 3) if k % 2 else mat("#ffb84a", 3), B)


def horns(H, M, arms):                                     # a broad one with a horned helmet, a beard, and an axe
    c, g = mat("#5c6378"), mat("#d59a34"); cube((-1.45, -1.40, 1.75), (1.45, 1.45, 2.75), c, H); cube((-1.5, -1.45, 1.70), (1.5, 1.5, 2.0), g, H); cube((-0.2, -1.55, 0.9), (0.2, -1.3, 2.6), g, H); cube((-1.0, -1.55, -1.1), (1.0, -1.15, 0.45), mat("#c0562a"), H); cube((-0.55, -1.5, -1.8), (0.55, -1.2, -1.0), mat("#a9481f"), H)
    for sx in (-1, 1): cube((sx * 1.9 - 0.5, -0.4, 2.1), (sx * 1.9 + 0.5, 0.4, 2.75), mat("#e6d9bd"), H); cube((sx * 2.3 - 0.28, -0.3, 2.7), (sx * 2.3 + 0.28, 0.3, 3.7), mat("#d5c5a2"), H)
    B = arms[0] @ rot(60, "X") @ rot(-14, "Y"); cube((-0.2, -0.2, -2.2), (0.2, 0.2, 4.4), mat("#6b3f24"), B)
    for sx in (-1, 1): cube((sx * 0.9 - 0.7, -0.16, 2.6), (sx * 0.9 + 0.7, 0.16, 4.2), mat("#9aa3b8"), B); cube((sx * 1.75 - 0.25, -0.12, 2.2), (sx * 1.75 + 0.25, 0.12, 4.6), mat("#cfd6e4"), B)


def lantern(H, M, arms):                                   # a small one with a plum hat and a lantern on a pole
    c = mat("#7a3a78"); cube((-1.9, -1.9, 2.1), (1.9, 1.9, 2.45), c, H); cube((-1.15, -1.1, 2.4), (1.15, 1.15, 3.4), c, H); cube((-0.75, -0.6, 3.4), (0.75, 0.9, 4.2), mat("#64306a"), H); cube((-1.2, -1.16, 2.45), (1.2, 1.2, 2.8), mat("#f0b040"), H); cube((-1.4, -0.4, -0.6), (1.4, 1.4, 1.9), mat("#d8893a"), H)
    B = arms[0] @ rot(60, "X"); cube((-0.15, -0.15, -2.5), (0.15, 0.15, 3.8), mat("#6b3f24"), B); cube((-0.7, -0.7, 3.7), (0.7, 0.7, 5.1), TEAL[1], B); [cube((-0.8, -0.8, z), (0.8, 0.8, z + 0.25), mat("#2a2434"), B) for z in (3.5, 5.05)]


def golem(at, turn, size, body, eye):
    """A stone creature: a wide block for a chest, no neck, fists on the ground, one glowing slit."""
    M = Matrix.Translation(at) @ rot(turn, "Z") @ Matrix.Scale(size, 4); C = [mat(c) for c in body]
    cube((-2.2, -1.2, 2.2), (2.2, 1.3, 6), C[0], M); cube((-1.3, -1.7, 5.0), (1.3, 0.8, 7.2), C[1], M); cube((-0.95, -1.76, 6.0), (0.95, -1.68, 6.4), eye, M); cube((-1.5, -1.3, 7.0), (0.2, 0.6, 7.7), C[2], M); cube((-0.5, -1.27, 3.4), (0.5, -1.18, 4.6), eye, M)
    for sx in (-1, 1): cube((sx * 1.2 - 0.75, -0.8, 0), (sx * 1.2 + 0.75, 0.9, 2.3), C[2], M); cube((sx * 3.0 - 0.8, -0.9, 3.0), (sx * 3.0 + 0.8, 0.9, 6.3), C[1], M); cube((sx * 3.2 - 1.0, -1.7, 0.4), (sx * 3.2 + 1.0, 0.6, 3.1), C[0], M)


def cap(at, turn, size, color):
    """A mushroom on feet with two round eyes made of squares."""
    M = Matrix.Translation(at) @ rot(turn, "Z") @ Matrix.Scale(size, 4); w = mat("#d8c8b4"); cube((-0.9, -0.9, 0.5), (0.9, 0.9, 2.3), w, M); [cube((sx * 0.5 - 0.35, -0.9, 0), (sx * 0.5 + 0.35, 0.5, 0.5), mat("#8d6f5c"), M) for sx in (-1, 1)]; [cube((sx * 0.42 - 0.2, -0.98, 1.3), (sx * 0.42 + 0.2, -0.88, 1.8), TEAL[1], M) for sx in (-1, 1)]; cube((-1.8, -1.8, 2.2), (1.8, 1.8, 3.1), color, M); cube((-1.2, -1.2, 3.1), (1.2, 1.2, 3.8), color, M)
    for x, y, z in ((-1.2, -1.85, 2.5), (0.5, -1.85, 2.4), (-0.4, -1.25, 3.3), (1.0, 0.2, 3.02)): cube((x, y, z), (x + 0.6, y + 0.6 if y > -1 else y + 0.1, z + 0.5 if y < -1 else z + 0.12), mat("#f0dcc0"), M)


hero((0.6, -4.5, 0.2), 6, 1.45, "#d9985f", "#b4531f", "#3b3350", "#f0a03a", hood, 38, 14)
hero((-9.2, 0.5, 0.1), 22, 1.30, "#c98658", "#4a5a7a", "#51382e", "#c98a2e", horns, -32, 9)
hero((9.0, -0.5, 0.1), -20, 1.22, "#e3ab78", "#2f7f80", "#5b3350", "#e8963a", lantern, 30, 9)
golem((-17, 9, 1.5), 30, 1.35, ("#51475c", "#64586c", "#3f374a"), TEAL[1]); golem((17.5, 8, 1.5), -30, 1.45, ("#5c3d3a", "#734a40", "#46302f"), LAVA[1]); golem((-4.6, 13, 0), 8, 0.85, ("#51475c", "#64586c", "#3f374a"), LAVA[2])
for at, t, z, c in (((-16.5, -5, 1.4), 35, 1.15, "#c23b2a"), ((15.6, -7.5, 1.4), -28, 1.3, "#1c8a86"), ((5.4, 8.5, 0), -12, 0.9, "#c23b2a"), ((-6.6, -10.5, 0), 25, 0.95, "#8a4a9a"), ((20, 0, 3.4), -40, 1.0, "#d8792a")): cap(at, t, z, mat(c))
for k in range(150):                                        # rubble and sparks thrown out by the gate
    a, d = r.uniform(-1.3, 1.3), r.uniform(5, 30); p = Vector((math.sin(a) * d, 20 - math.cos(a) * d, r.uniform(2, 15))); q = Matrix.Translation(p) @ Matrix.Rotation(r.uniform(0, 6.3), 4, Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()); e = r.uniform(0.12, 0.30) if k % 3 else r.uniform(0.4, 0.9)
    if (p - Vector((0, -4, 14))).length > 7: cube((-e, -e, -e), (e, e, e), r.choice(LAVA[:3]) if k % 3 else r.choice(WARM + STONE), q)
for name, bm in groups.items(): me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mats[name]); s.collection.objects.link(bpy.data.objects.new(name, me))
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.34, 0.24, 0.52, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.42
def lamp(kind, at, to, energy, color, size): l = bpy.data.lights.new("l", kind); l.energy = energy; l.color = color; setattr(l, "angle" if kind == "SUN" else "size", size); o = bpy.data.objects.new("l", l); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
lamp("SUN", (-14, -30, 30), (0, 0, 4), 2.4, (1, 0.72, 0.50), 0.03); lamp("AREA", (26, -20, 16), (4, 0, 5), 5200, (0.25, 0.85, 0.90), 8)
c = bpy.data.cameras.new("c"); c.lens = 40; o = bpy.data.objects.new("c", c); s.collection.objects.link(o); s.camera = o; e = Vector((0, -31, 21)); o.location = e; o.rotation_euler = (Vector((0, 3, 5.6)) - e).to_track_quat("-Z", "Y").to_euler()
use_gpu(); s.cycles.samples = SAMPLES; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.view_settings.view_transform = "Standard"; s.view_settings.look = "None"; s.render.resolution_x, s.render.resolution_y = 2048, 1792; s.render.resolution_percentage = SHARE; s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 92; s.render.filepath = str(OUT / "color.jpg"); bpy.ops.render.render(write_still=True)
(OUT / "material.json").write_text(json.dumps({"id": "print-block-dungeon", "about": "Cotton comforter cover printed with our own blocky dungeon adventure. One picture, uv from 0 to 1", "source": "made for this project (make.py)", "license": "made for this project", "color": "#dcd2cc", "roughness": 0.86, "sheen": 0.12, "size_m": [2.0, 1.75], "files": {"color": "color.jpg"}}, indent=2) + "\n")
