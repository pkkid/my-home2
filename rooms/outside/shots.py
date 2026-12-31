"""Path-traced pictures of the outside for checking it, without putting the whole house together first.

    pipeline/capped.sh 7 flock build/gpu.lock .tools/blender/blender -b --factory-startup -P rooms/outside/shots.py -- [--samples 96] [--size 1280] name[:time] ...

Cameras are in shots.json. Pictures go to build/shots-outside/. Needs build/house/<chunk>/room.blend of the rooms behind the windows, listed as "with"."""
import json, math, pathlib, sys
import bpy
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
from bl.common import use_gpu
from bl.lights import Lights
from bl.whole import gather

args = sys.argv[sys.argv.index("--") + 1:]; take = lambda n, d: int(args.pop(args.index(n) + 1)) if n in args else d
SAMPLES, SIZE = take("--samples", 96), take("--size", 1280); args = [a for a in args if not a.startswith("--")]; C = json.loads((pathlib.Path(__file__).parent / "shots.json").read_text()); cfg = json.loads((ROOT / "build/house/scene.json").read_text()); out = ROOT / "build/shots-outside"; out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); rooms = sorted({r for a in args for r in C[a.split(":")[0]]["with"].split(",")}); gather(["outside", *rooms]); cfg["lamps"] = {n: l for n, l in cfg["lamps"].items() if any(o.get("lamp") == n for o in bpy.data.objects)}
s = bpy.context.scene; s.render.engine = "CYCLES"; use_gpu(); L = Lights(cfg); s.cycles.samples = SAMPLES; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.denoising_use_gpu = True; s.cycles.max_bounces = 8; s.cycles.diffuse_bounces = 5
s.render.resolution_x, s.render.resolution_y = SIZE, SIZE * 9 // 16; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.clip_start = 0.02
for a in args:
    name, time = (a.split(":") + ["day"])[:2]; c = C[name]; cam.location = c["eye"]; cam.rotation_euler = (Vector(c["target"]) - Vector(c["eye"])).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(c["fov"]); L.off(); L.sky(time); L.sunlight(time)
    if time == "night": [L.lamp(n, 1, tint=True) for n, l in cfg["lamps"].items() if time in (l.get("on_at") or ())]
    s.view_settings.exposure = math.log2(cfg["times"][time]["exposure"]["out"]); s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 92; s.render.filepath = str(out / f"{name}-{time}.jpg"); bpy.ops.render.render(write_still=True); print("shot", name, time)
