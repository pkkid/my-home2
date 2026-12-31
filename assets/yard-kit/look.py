"""Outdoor test pictures of finished assets on the processor, so that nobody has to wait for the graphics card.
    pipeline/capped.sh 6 .tools/blender/blender -b --factory-startup -P assets/yard-kit/look.py -- out.jpg [--night] [--samples 32] [--res 960x640] [--ground "#hex"] asset[@x,y,z,turn] ... name=ex,ey,ez>tx,ty,tz@fov ...
Several views are put side by side in one picture, two in a row. --open part=degrees turns a moving part."""
import json, math, pathlib, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "pipeline"))
from bl.common import ROOT, srgb
a = sys.argv[sys.argv.index("--") + 1:]; out = a.pop(0); opt = {"samples": "32", "res": "960x640", "ground": "#6f7a4c", "sun": "-35,48"}; assets, views, turn = [], [], []; night = False
while a:
    q = a.pop(0)
    if q == "--night": night = True
    elif q == "--open": turn.append(a.pop(0).split("="))
    elif q.startswith("--"): opt[q[2:]] = a.pop(0)
    elif ">" in q: views.append(q)
    else: assets.append(q)
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
for q in assets:
    n, _, at = q.partition("@"); x, y, z, t = [float(v) for v in at.split(",")] if at else (0, 0, 0, 0); spec = json.loads((ROOT / "assets" / n / "asset.json").read_text())
    with bpy.data.libraries.load(str(ROOT / "build/assets" / n / "asset.blend")) as (src, dst): dst.objects = src.objects
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(t), 4, "Z"); names = {o.name.split(".")[0]: o for o in dst.objects}
    for o in dst.objects: s.collection.objects.link(o)
    for part, deg in turn:
        for m in spec.get("moving", []):
            if m["object"] == part and part in names:
                o = names[part]; ax = Vector(m["axis"]); d = float(deg); o.matrix_basis = o.matrix_basis @ (Matrix.Translation(ax * d) if m["type"] == "slide" else Matrix.Rotation(math.radians(d), 4, ax))
    bpy.context.view_layer.update()
    for o in dst.objects:
        if o.parent is None: o.matrix_world = M @ o.matrix_world
if opt["ground"] != "none":
    g = bpy.data.materials.new("g"); g.use_nodes = True; b = g.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*srgb(opt["ground"]), 1); b.inputs["Roughness"].default_value = 0.9
    me = bpy.data.meshes.new("g"); z = float(opt.get("level", 0)); me.from_pydata([(-60, -60, z), (60, -60, z), (60, 60, z), (-60, 60, z)], [], [(0, 1, 2, 3)]); me.materials.append(g); s.collection.objects.link(bpy.data.objects.new("g", me))
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.55, 0.72, 1.0, 1); bg.inputs[1].default_value = 0.02 if night else 0.9
if not night:
    l = bpy.data.lights.new("sun", "SUN"); l.energy = 4.2; l.angle = 0.009; l.color = (1, 0.95, 0.87); o = bpy.data.objects.new("sun", l); s.collection.objects.link(o); az, el = (math.radians(float(v)) for v in opt["sun"].split(",")); o.rotation_euler = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).to_track_quat("Z", "Y").to_euler()
s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = 12; s.cycles.samples = int(opt["samples"]); s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 5
s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = float(opt.get("exposure", -0.6 if not night else 1.5)); s.render.resolution_x, s.render.resolution_y = (int(v) for v in opt["res"].split("x")); s.render.image_settings.file_format = "PNG"; s.render.use_persistent_data = True
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; cam.data.clip_start = 0.005; W, H = s.render.resolution_x, s.render.resolution_y; P = []
for v in views:
    path, _, fov = v.split("=", 1)[1].partition("@"); e, t = ([float(x) for x in p.split(",")] for p in path.split(">")); cam.location = e; cam.rotation_euler = (Vector(t) - Vector(e)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(float(fov or 45)); f = str(pathlib.Path(out).with_suffix("")) + "-tmp.png"; s.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f, check_existing=False); d = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(d); P.append(d.reshape(H, W, 4)); bpy.data.images.remove(im); pathlib.Path(f).unlink()
cols = 1 if len(P) == 1 else 2; P += [np.ones_like(P[0])] * (-len(P) % cols); R = [np.concatenate(P[i:i + cols], 1) for i in range(0, len(P), cols)][::-1]; A = np.concatenate(R, 0); im = bpy.data.images.new("o", A.shape[1], A.shape[0]); im.pixels.foreach_set(A.ravel()); im.filepath_raw = out; im.file_format = "JPEG"; im.save(); print("saved", out)
