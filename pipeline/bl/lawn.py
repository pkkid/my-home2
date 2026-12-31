"""Renders a tileable mown lawn from modeled blades, so the ground far away matches the real blades close by.

    blender -b --factory-startup -P pipeline/bl/lawn.py       writes materials/ground-lawn/
"""
import json, math, pathlib, sys
import bpy, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import ROOT, reset, use_gpu
from bl.plants import leaf_material, mesh

SIZE, PX, COUNT = 2.0, 2048, 128000
cfg = json.loads((ROOT / "plants/grass-lawn.json").read_text()); rng = np.random.default_rng(2)
lin = lambda h: np.array([((c / 255 + 0.055) / 1.055) ** 2.4 for c in bytes.fromhex(h[1:])])


def blades(n):
    root = rng.uniform(0, SIZE, (n, 2)); a = rng.uniform(0, 2 * np.pi, n); lean = np.abs(rng.normal(0, 0.42, n)) + 0.12
    h = cfg["height"] * rng.normal(1, 0.17, n).clip(0.45, 1.4); w = cfg["width"] * rng.normal(1, 0.2, n).clip(0.6, 1.5)
    d = np.stack([np.cos(a), np.sin(a)], 1); s = np.stack([-d[:, 1], d[:, 0]], 1)
    t = np.array([0, 0.5, 1.0]); P = np.zeros((n, 5, 3)); N = np.zeros((n, 5, 3)); up = np.sqrt(1 - np.clip(lean * 0.8, 0, 0.9) ** 2)
    for k, (u, side) in enumerate(((0, -1), (0, 1), (0.55, -1), (0.55, 1), (1, 0))):
        P[:, k, :2] = root + d * (lean * h * u ** 1.7)[:, None] + s * (side * w / 2 * (1 - 0.25 * u))[:, None]; P[:, k, 2] = h * u * up
        N[:, k, :2] = -d * (0.75 - 0.3 * u) + s * side * 0.3; N[:, k, 2] = 0.55 + lean * u
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    mix = rng.random(n); c = np.where(mix[:, None] < 0.7, lin(cfg["color"]), np.where(mix[:, None] < 0.94, lin(cfg["fresh"]), lin(cfg["dry"]))) * np.exp(rng.normal(0, 0.13, (n, 1)))
    C = np.repeat(c[:, None], 5, 1) * np.array([0.7, 0.7, 1, 1, 1.12])[None, :, None]
    I = np.array([[0, 3, 1], [0, 2, 3], [2, 4, 3]])[None] + (np.arange(n) * 5)[:, None, None]
    return P.reshape(-1, 3), I.reshape(-1, 3), N.reshape(-1, 3), C.reshape(-1, 3)


reset(); print("device", use_gpu())
P, I, N, C = blades(COUNT)
me = mesh("tile", P, I, N, {"tint": ("FLOAT_VECTOR", C), "thick": ("FLOAT", np.zeros(len(P)))}); me.materials.append(leaf_material())
for x in (-1, 0, 1):
    for y in (-1, 0, 1):
        o = bpy.data.objects.new("tile", me); o.location = (x * SIZE, y * SIZE, 0); bpy.context.scene.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=SIZE * 3, location=(SIZE / 2, SIZE / 2, 0)); soil = bpy.data.materials.new("soil"); soil.use_nodes = True
soil.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(lin(cfg["soil"])), 1); bpy.context.object.data.materials.append(soil)
s = bpy.context.scene; w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.ortho_scale = SIZE; cam.location = (SIZE / 2, SIZE / 2, 2); s.collection.objects.link(cam); s.camera = cam
s.render.resolution_x = s.render.resolution_y = PX; s.cycles.samples = 128; s.cycles.use_denoising = True; s.cycles.denoising_use_gpu = True; s.view_settings.view_transform = "Raw"
v = s.view_layers[0]; v.use_pass_normal = True
s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_depth = "16"
out = ROOT / "materials/ground-lawn"; out.mkdir(parents=True, exist_ok=True); tmp = ROOT / "build/lawn"; tmp.mkdir(parents=True, exist_ok=True)


def shoot(name):
    s.render.filepath = str(tmp / f"{name}.exr"); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(s.render.filepath, check_existing=False); im.colorspace_settings.name = "Non-Color"
    a = np.empty(PX * PX * im.channels, np.float32); im.pixels.foreach_get(a); return a.reshape(PX, PX, -1)[..., :3]


# Under an even white sky, light that comes back is the lawn's true color, its own shade included.
color = shoot("color")
for m in (me.materials[0], soil):                       # then the blade directions
    nt = m.node_tree; g, e, k = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeVectorMath"); k.operation = "MULTIPLY_ADD"
    k.inputs[1].default_value = k.inputs[2].default_value = (0.5, 0.5, 0.5); nt.links.new(g.outputs["Normal"], k.inputs[0]); nt.links.new(k.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL").inputs[0])
s.cycles.use_denoising = False; s.cycles.samples = 32; s.cycles.max_bounces = 0
normal = shoot("normal") * 2 - 1; normal[..., 2] = np.abs(normal[..., 2]) + 0.6; normal /= np.linalg.norm(normal, axis=-1, keepdims=True)


def save(name, a, srgb):
    im = bpy.data.images.new(name, PX, PX); a = np.clip(a, 0, 1); a = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055) if srgb else a
    im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([a, np.ones((PX, PX))]).astype(np.float32).ravel()); im.filepath_raw = str(out / name); im.file_format = "JPEG"
    im.save(quality=90)


save("color.jpg", color, True); save("normal.jpg", normal * 0.5 + 0.5, False)
mean = color.mean((0, 1)); print("LAWN mean color", mean.round(4), "blade", lin(cfg["color"]).round(4))
(out / "material.json").write_text(json.dumps({"id": "ground-lawn", "color": "#ffffff", "roughness": 0.95, "size_m": [SIZE, SIZE], "normal_strength": 0.6, "untile": 2.6, "files": {"color": "color.jpg", "normal": "normal.jpg"}, "mean": [round(float(x), 4) for x in mean],
    "source": "Rendered by pipeline/bl/lawn.py from modeled blades", "license": "Original work"}, indent=2) + "\n")
