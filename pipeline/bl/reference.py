"""Path traces reference pictures for comparing with the browser.

    blender -b build/<scene>/scene.blend -P pipeline/bl/reference.py -- <scene config> <out dir> camera:time:lamps[:open] ...

lamps: off, start (what is on at that time of day), or names joined with +. open: for the house, parts of the names of what is open, joined with +.
"""
import json, math, pathlib, sys
import bpy
from mathutils import Vector
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import use_gpu
from bl.lights import Lights

args = sys.argv[sys.argv.index("--") + 1:]
cfg, out = json.loads(pathlib.Path(args[0]).read_text()), pathlib.Path(args[1]).resolve()
HOUSE = "chunks" in cfg
if HOUSE:                                                      # the rooms that the cameras can see
    from bl.whole import gather, pose
    from bl.house import ROOMS, Z
    def inside(c):
        x, y, z = c["eye"]; best = "outside"
        for r, v in ROOMS.items():
            P = v["floor"]; hit = False
            for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
                if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: hit = not hit
            if hit and 0 < z - Z[v["level"]] < 3.6 and (best == "outside" or Z[v["level"]] > Z[ROOMS[best]["level"]]): best = r
        return cfg["zone_of"].get(best, best)
    need = {"outside"}
    for a in args[2:]:
        if ":" in a: z = inside(cfg["cameras"][a.split(":")[0]]); need |= {cfg["zones"][q]["chunk"] for q in (z, *cfg["see"].get(z, {})) if q in cfg["zones"]}
    bpy.ops.wm.read_factory_settings(use_empty=True); gather([c for c in cfg["chunks"] if c in need]); cfg["lamps"] = {n: l for n, l in cfg["lamps"].items() if any(o.get("lamp") == n for o in bpy.data.objects)}
s = bpy.context.scene; s.render.engine = "CYCLES"
use_gpu(); L = Lights(cfg)
s.cycles.samples = 512; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.denoising_use_gpu = True; s.cycles.max_bounces = 16; s.cycles.diffuse_bounces = 12
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1600, 900, 100
s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam
SAMPLES = int(args.pop(args.index("--samples") + 1)) if "--samples" in args else 0; args = [a for a in args if a != "--samples"]
for shot in args[2:]:
    name, time, lamps, *opened = shot.split(":")
    c = cfg["cameras"][name]
    cam.location = c["eye"]; cam.rotation_euler = (Vector(c["target"]) - Vector(c["eye"])).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "VERTICAL"; cam.data.angle = math.radians(c["fov"]); cam.data.clip_start = 0.02
    if cfg.get("door"):
        bpy.data.objects[cfg["door"]["object"]].rotation_euler.z = math.radians(cfg["door"]["open_deg"]) if opened else 0
    if HOUSE: pose(cfg, lambda e: 1 if opened and any(w and w in e["id"] for w in opened[0].split("+")) else e["start"])
    L.off(); L.sky(time); L.sunlight(time)
    s.cycles.samples = SAMPLES or (512 if lamps == "off" else 3072)         # lamps inside shades are hard to sample
    if lamps == "start": lamps = "+".join(n for n, l in cfg["lamps"].items() if time in (l.get("on_at") or ()))
    for lamp in filter(None, lamps.split("+")):
        if lamp != "off":
            L.lamp(lamp, 1, tint=True)
    s.view_settings.exposure = math.log2(cfg["times"][time]["exposure"]["out" if c.get("out") else "in"])
    white = cfg["times"][time].get("white") if not c.get("out") else None                       # the camera's white balance, as in the browser
    s.view_settings.use_curve_mapping = bool(white)
    if white: cm = s.view_settings.curve_mapping; cm.extend = "EXTRAPOLATED"; cm.use_clip = False; cm.white_level = [1 / v for v in white]; cm.update()
    s.render.image_settings.file_format = "PNG"; s.render.filepath = str(out / f"{shot.replace(':', '_')}.png")
    bpy.ops.render.render(write_still=True)
