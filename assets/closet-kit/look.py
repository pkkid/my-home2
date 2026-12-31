"""Pictures of finished pieces side by side, or of a layout, as a visitor sees them. Not part of any build.
    pipeline/capped.sh 5 .tools/blender/blender -b --factory-startup -P assets/closet-kit/look.py -- out.png id[:turn[:x,y,z]] ... [--gap 0.6] [--eye x,y,z] [--at x,y,z] [--fov 40] [--samples 48] [--size 1500x1000] [--room closet-id]
"""
import argparse, fcntl, json, math, pathlib, sys
import bpy
from mathutils import Matrix, Vector as V
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "pipeline"))
from bl.common import ROOT, box, material, reset, use_gpu
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("ids", nargs="*"); ap.add_argument("--gap", type=float, default=0.6); ap.add_argument("--eye"); ap.add_argument("--at"); ap.add_argument("--fov", type=float, default=40); ap.add_argument("--samples", type=int, default=48); ap.add_argument("--size", default="1500x1000"); ap.add_argument("--room", action="append", default=[]); ap.add_argument("--cpu", action="store_true")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:]); reset(); num = lambda s: [float(q) for q in s.split(",")]


def bring(id, m):
    with bpy.data.libraries.load(str(ROOT / "build/assets" / id / "asset.blend")) as (a, b): b.objects = a.objects
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
        if not o.parent: o.matrix_world = m @ o.matrix_world
    return b.objects


def light(at, to, power, side, color=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.size = side; l.energy = power; l.color = color; o = bpy.data.objects.new("a", l); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (V(to) - V(at)).to_track_quat("-Z", "Y").to_euler()


def shoot(eye, at, fov, out):
    s = bpy.context.scene; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.location = eye; cam.rotation_euler = (V(at) - V(eye)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(fov); cam.data.clip_start = 0.01; s.render.resolution_x, s.render.resolution_y = map(int, A.size.split("x")); s.render.filepath = out; s.render.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True)


s = bpy.context.scene; s.render.engine = "CYCLES"
if not A.cpu: lock = open(ROOT / "build/gpu.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX); use_gpu()
s.cycles.samples = A.samples; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 6; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.8, 0.85, 0.9, 1); bg.inputs[1].default_value = 0.35
if A.room:
    H = json.loads((ROOT / "house/house.json").read_text())
    for room in A.room:
        r = H["rooms"][room]; z = H["levels"][r["level"]]["z"]; door = next(o for o in H["openings"] if room in o.get("rooms", [])); xs, ys = zip(*r["floor"]); x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); t = 0.11; W = "paint-e2ded6"; top = z + r["ceiling"]
        cx, cy = door["center"]; hw = door["width"] / 2; mid = V(((x0 + x1) / 2, (y0 + y1) / 2, 0)); turned = abs(cx - mid.x) > (x1 - x0) / 2; n = V((math.copysign(1, cx - mid.x), 0, 0)) if turned else V((0, math.copysign(1, cy - mid.y), 0))
        box("floor", (x0 - 3, y0 - 3, z - 0.05), (x1 + 3, y1 + 3, z), "floor-oak-dark" if z > 1 else "floor-laminate-honey", 0); box("lid", (x0 - 3, y0 - 3, top), (x1 + 3, y1 + 3, top + 0.05), "paint-f0efec", 0)
        walls = dict(l=((x0 - t, y0 - t), (x0, y1 + t)), r=((x1, y0 - t), (x1 + t, y1 + t)), f=((x0 - t, y0 - t), (x1 + t, y0)), b=((x0 - t, y1), (x1 + t, y1 + t))); open_ = ("r" if n.x > 0 else "l") if turned else ("b" if n.y > 0 else "f")
        for k, (a, b) in walls.items():
            if k != open_: box(k, (*a, z), (*b, top), W, 0); continue
            if turned: parts = [((a[0], a[1] - 1), (b[0], cy - hw), z, top), ((a[0], cy + hw), (b[0], b[1] + 1), z, top), (a, b, z + door["top"], top)]
            else: parts = [((a[0] - 1, a[1]), (cx - hw, b[1]), z, top), ((cx + hw, a[1]), (b[0] + 1, b[1]), z, top), (a, b, z + door["top"], top)]
            for i, (p, q, u, v) in enumerate(parts): box(f"{k}{i}", (*p, u), (*q, v), W, 0)
        L = json.loads((ROOT / f"build/closets/{room}.json").read_text()); at_ = {}
        for i in L["items"]:
            p = i.get("mount", i["position"]); m = Matrix.Translation(p) @ Matrix.Rotation(math.radians(i.get("rotation", 0)), 4, "Z") @ Matrix.Rotation(math.radians(i.get("roll", 0)), 4, "Y") @ Matrix.Rotation(math.radians(-i.get("tilt", 0)), 4, "X"); bring(i["asset"], m)
        d = V((cx, cy, 0)); eye = d + n * 0.95 + V((0, 0, z + 1.62)); side = V((-n.y, n.x, 0)); light(d + n * 1.7 + V((0, 0, top - 0.1)) + side * 0.5, d + V((0, 0, z + 1)), 45, 0.9, (1, 0.95, 0.88)); at = d - n * 0.25 + V((0, 0, z + 1.12)); shots = [("", eye, at), ("-left", eye + side * 0.45, at - side * 0.12 + V((0, 0, 0.1))), ("-low", d + n * 0.8 + V((0, 0, z + 1.1)), d - n * 0.2 + V((0, 0, z + 0.45)))]
        for tag, e, a in shots: shoot(e, a, 74, A.out.replace(".png", f"-{room}{tag}.png"))
else:
    x = 0.0; lo, hi = V((9, 9, 9)), V((-9, -9, -9))
    for q in A.ids:
        id, *more = q.split(":"); turn = float(more[0]) if more and more[0] else 0; at = V(num(more[1])) if len(more) > 1 else V((x, 0, 0)); x += A.gap; objs = bring(id, Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")); bpy.context.view_layer.update()
        for o in objs:
            for c in o.bound_box: p = o.matrix_world @ V(c); lo = V(map(min, lo, p)); hi = V(map(max, hi, p))
    mid, r = (lo + hi) / 2, (hi - lo).length / 2; box("floor", (-40, -40, lo.z - 0.06), (40, 40, lo.z - 0.0005 if lo.z > -0.01 else lo.z - 0.05), "paint-9a9894", 0)
    light(mid + V((-2.2, -2.4, 2.6)) * r * 1.3, mid, 160 * r * r, 1.4 * r, (1, 0.95, 0.88)); light(mid + V((2.8, -1.2, 1.4)) * r * 1.3, mid, 50 * r * r, 2.4 * r, (0.88, 0.94, 1)); light(mid + V((0.6, 2.8, 2.2)) * r * 1.3, mid, 70 * r * r, 1.4 * r)
    at = num(A.at) if A.at else mid; eye = num(A.eye) if A.eye else mid + V((0, -1, 0.16)).normalized() * r / math.tan(math.radians(A.fov / 2)) * 1.0; shoot(eye, at, A.fov, A.out)
