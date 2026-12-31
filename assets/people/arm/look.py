"""Pictures of the arms alone, to compare them with photographs of real ones. Not part of the build.

    flock build/gpu.lock .tools/blender/blender -b --factory-startup -P assets/people/arm/look.py -- <picture> <view> <points.npz> ...

Every npz has p, f, uv, n (dense.py, or a grip of grips.py with its thing in q and g). view: turn around the arm and tilt in degrees, "eye" and "at" as x,y,z/x,y,z, or "sides" for four turns.
"""
import math, pathlib, sys
import bpy, numpy as np
from mathutils import Vector
R = pathlib.Path(__file__).resolve().parents[3]; path, view, *files = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; tex = R / "materials/skin-arm"
def surface(name, color, rough, skin=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; t = m.node_tree
    if skin: b.inputs["Subsurface Weight"].default_value = 0.12; b.inputs["Subsurface Radius"].default_value = (0.009, 0.003, 0.0015); b.inputs["Subsurface Scale"].default_value = 1
    if skin and (tex / "color.jpg").exists() and view[-1] != "!":
        for n, k in (("color", "Base Color"), ("roughness", "Roughness"), ("normal", "Normal")):
            i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(tex / f"{n}.jpg")); i.image.colorspace_settings.name = "sRGB" if n == "color" else "Non-Color"
            if n == "normal": q = t.nodes.new("ShaderNodeNormalMap"); t.links.new(i.outputs[0], q.inputs["Color"]); t.links.new(q.outputs[0], b.inputs["Normal"])
            elif n == "roughness": q = t.nodes.new("ShaderNodeMapRange"); q.inputs[3].default_value, q.inputs[4].default_value = 0.35, 0.70; t.links.new(i.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], b.inputs[k])
            else: t.links.new(i.outputs[0], b.inputs[k])
    return m
SKIN, NAIL, THING = surface("skin", (0.58, 0.32, 0.22), 0.5, True), surface("nail", (0.66, 0.40, 0.32), 0.32), surface("thing", (0.10, 0.11, 0.12), 0.45)
def put(p, f, mat, n=None, uv=None):
    me = bpy.data.meshes.new("m"); me.from_pydata(p.tolist(), [], f.tolist()); o = bpy.data.objects.new("m", me); s.collection.objects.link(o); me.materials.append(mat); me.shade_smooth()
    if uv is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.reshape(-1).astype(np.float32))
    if n is not None: me.normals_split_custom_set_from_vertices(n.tolist())
    return o
turns = (0, 90, 180, 270) if view.startswith("sides") else (0,); wide = 0.2; k = 0; low, high = np.full(3, 9.0), np.full(3, -9.0)
for f in files:
    d = np.load(f); textured = (tex / "color.jpg").exists() and view[-1] != "!"; p, n = d["p"].astype(float), d["soft" if textured else "n"].astype(float); nails = [q.astype(float) for q in d["nails"]]; things = [(d["q"].astype(float), d["g"])] if "q" in d else []
    for a in turns:
        if view.startswith("sides"):
            t = math.radians(a); T = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]); y = -p[:, 1]; T = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ T; T = np.diag([1, 1, 1]) @ T; move = np.array([k * wide, 0, 0])      # the fingers up
        else: T, move = np.eye(3), np.zeros(3)
        k += 1; go = lambda q: q @ T.T + move; q = go(p); put(q, d["f"], SKIN, n @ T.T, d["uv"]); [put(go(c), d["nail_f"], NAIL) for c in nails]; [put(go(c), g, THING) for c, g in things]; low, high = np.minimum(low, q.min(0)), np.maximum(high, q.max(0))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; mid = (low + high) / 2; W, HGT = 1600, 1200
if view.startswith("sides"): cam.data.type = "ORTHO"; W = 480 * k; HGT = 1300; cam.data.ortho_scale = max(high[0] - low[0] + 0.03, (high[2] - low[2] + 0.02) * W / HGT); eye, at = mid + [0, -3, 0], mid
else: eye, at = (np.array([float(c) for c in q.split(",")]) for q in view.strip("!").split("/")[:2]); cam.data.angle = math.radians(float(view.strip("!").split("/")[2]) if view.count("/") > 1 else 35)
cam.location = eye; cam.rotation_euler = Vector(at - eye).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_start = 0.01
span = max(high - low)
for way, power, size in (((-0.8, -0.7, 0.9), 30, 0.5), ((1.0, -0.5, 0.2), 6, 1.0), ((0.4, 0.9, 0.8), 18, 0.6)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = power * (span / 0.7) ** 2; l.size = size * span; o = bpy.data.objects.new("l", l); s.collection.objects.link(o); o.location = Vector(mid) + Vector(way) * span * 1.5; o.rotation_euler = (Vector(mid) - o.location).to_track_quat("-Z", "Y").to_euler()
s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.30, 0.33, 0.36, 1); s.world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
s.render.engine = "CYCLES"; c = bpy.context.preferences.addons["cycles"].preferences; c.compute_device_type = "OPTIX"; c.get_devices(); [setattr(q, "use", True) for q in c.devices]; s.cycles.device = "GPU"; s.cycles.samples = 64; s.cycles.use_denoising = True; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.render.resolution_x, s.render.resolution_y = W, HGT; s.render.filepath = path; bpy.ops.render.render(write_still=True)
