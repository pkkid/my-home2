"""Quick path traced pictures of parts of the house, long before anything is baked.

    pipeline/run.sh look <chunk>[+<chunk> ...] [lamps=all|off|a+b] [time=day] [out=<folder>] <x,y,z>x,y,z[@fov]> ... or the name of a corner: <room>-1 to <room>-4
"""
import json, math, os, pathlib, sys
import bpy
from mathutils import Vector
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import ROOT, use_gpu
from bl.lights import Lights
from bl.whole import corners, gather
args = sys.argv[sys.argv.index("--") + 1:]; chunks = args.pop(0).split("+"); opt = dict(a.split("=", 1) for a in args if "=" in a); shots = [a for a in args if "=" not in a]
top = json.loads((ROOT / "rooms/house/scene.json").read_text()); cfg = dict(times=top["times"], lamps={}); bpy.ops.wm.read_factory_settings(use_empty=True)
for c in chunks: cfg["lamps"].update(json.loads((ROOT / "build/house" / c / "room.json").read_text())["lamps"])
gather(chunks); s = bpy.context.scene; s.render.engine = "CYCLES"; use_gpu(); time = opt.get("time", "day")
for o in bpy.data.objects:
    if o.get("unseen"): o.hide_render = True
L = Lights(cfg); s.cycles.samples = int(opt.get("samples", 160)); s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.denoising_use_gpu = True; s.cycles.max_bounces = 10; s.cycles.transparent_max_bounces = 96      # many flat trees stand behind each other
s.render.resolution_x, s.render.resolution_y = 1120, 630; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; at = {**corners(), **top["cameras"]}; out = pathlib.Path(opt.get("out", str(ROOT / "build/look" / "+".join(chunks)))).resolve(); out.mkdir(parents=True, exist_ok=True)
L.off(); L.sky(time); L.sunlight(time); lamps = opt.get("lamps", "off"); on = list(cfg["lamps"]) if lamps == "all" else [n for n in lamps.split("+") if n in cfg["lamps"]]
for n in on:
    if not cfg["lamps"][n].get("tv") and not cfg["lamps"][n].get("inside"): L.lamp(n, 1, tint=True)
for k, q in enumerate(shots):
    if q in at: c = at[q]; name = q
    else: v, _, f = q.partition("@"); a, b = v.split(">"); c = dict(eye=[float(x) for x in a.split(",")], target=[float(x) for x in b.split(",")], fov=float(f or 65)); name = f"view-{k + 1}"
    cam.location = c["eye"]; cam.rotation_euler = (Vector(c["target"]) - Vector(c["eye"])).to_track_quat("-Z", "Y").to_euler(); cam.data.sensor_fit = "VERTICAL"; cam.data.angle = math.radians(c["fov"]); cam.data.clip_start = 0.02
    s.view_settings.exposure = math.log2(cfg["times"][time]["exposure"]["out" if c.get("out") or opt.get("out_light") else "in"] * float(opt.get("bright", 0.45))); s.render.image_settings.file_format = "JPEG"; s.render.filepath = str(out / f"{name}.jpg"); bpy.ops.render.render(write_still=True); print("picture", s.render.filepath)
