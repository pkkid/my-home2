"""Path-traced pictures of the street, or of single assets, in the light of the house. On the processor unless --gpu is given, so that a light bake is not in the way.

    pipeline/capped.sh 4 .tools/blender/blender -b --factory-startup -P assets/street-kit/look.py -- [--samples 48] [--size 1280] [--only asset] [--with outside] [--gpu] name=ex,ey,ez>tx,ty,tz@fov:time ...

With --only the asset stands alone on lawn, its middle at 0, 0, its front toward the sun side. Without it, everything in layout.json is placed. Pictures go to build/frames/street/."""
import json, math, pathlib, sys
import bpy
from mathutils import Matrix, Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
from bl.common import add, material, use_gpu
from bl.lights import Lights

A = sys.argv[sys.argv.index("--") + 1:]; take = lambda n, d: type(d)(A.pop(A.index(n) + 1)) if n in A else d
N, SIZE, ONLY, WITH, HIDE = take("--samples", 48), take("--size", 1280), take("--only", ""), take("--with", ""), take("--hide", ""); GPU = "--gpu" in A; shots = [a for a in A if not a.startswith("--")]
bpy.ops.wm.read_factory_settings(use_empty=True); cfg = json.loads((ROOT / "build/house/scene.json").read_text()); cfg["lamps"] = {"windows": dict(lumens=5200, color="#ffcf96")}; lit = []


def put(asset, at, turn):
    f = ROOT / "build/assets" / asset / "asset.blend"
    if not f.exists(): print("missing", asset); return
    with bpy.data.libraries.load(str(f), link=False) as (src, dst): dst.objects = list(src.objects)
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        if o.type != "MESH": continue
        for s in o.material_slots: s.material = material(s.material.name.rsplit(".", 1)[0] if s.material.name[-4:-3] == "." else s.material.name)
        if o.parent is None: o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ o.matrix_world
        if o.get("role") == "light": o["lamp"] = "windows"; lit.append(o)


if WITH:
    from bl.whole import gather
    gather(WITH.split(","))
    for o in list(bpy.data.objects):
        if any(w and o.name.startswith(w) for w in HIDE.split(",")): bpy.data.objects.remove(o)
    import bmesh
    o = bpy.data.objects.get("outside-dynamic")
    if o:                                                               # without the plain houses, the road, and the lawn beyond it that this street replaces
        old = {i for i, m in enumerate(o.data.materials) if m.name.startswith("paint-c9c4ba")}; tar = {i for i, m in enumerate(o.data.materials) if "asphalt" in m.name}; print("materials", len(tar)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in old or f.calc_center_median().y < (-23.6 if abs(f.calc_center_median().x) < 30 and not f.material_index in tar else -16.45)], context="FACES"); b.to_mesh(o.data); b.free()
if ONLY:
    put(ONLY, (0, 0, 0), 180)
    me = bpy.data.meshes.new("lawn"); k = 60; me.from_pydata([(-k, -k, 0), (k, -k, 0), (k, k, 0), (-k, k, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c / 2 for c in (-k, -k, k, -k, k, k, -k, k)]); add("lawn", me, "ground-lawn")
else:
    for i in json.loads((ROOT / "assets/street-kit/layout.json").read_text())["items"]: put(i["asset"], i["mount"], i.get("rotation", 0))
if "--trees" in A:                                                      # trees.json as flat cards, bushes as grown plants
    import random
    from bl.plants import cards, place
    T, rnd = json.loads((ROOT / "assets/street-kit/trees.json").read_text()), random.Random(3); K = json.loads((ROOT / "build/plants/cards-woods/cards.json").read_text())["cards"]; brush = [t for t in T["far"] if t["height"] < 8]; tall = [t for t in T["near"] + T["far"] if t["height"] > 3 and t not in brush]; out_ = []
    for t in tall: k = rnd.randrange(len(K)); out_.append([*t["at"], t["height"] / K[k]["top"], k, rnd.random()])
    cards(dict(set="cards-woods", trees=out_), (-3, -8)); K = json.loads((ROOT / "build/plants/cards-brush/cards.json").read_text())["cards"]; cards(dict(set="cards-brush", trees=[[*t["at"], t["height"] / K[k % len(K)]["top"], k % len(K), rnd.random()] for k, t in enumerate(brush)]), (-3, -8)); place([dict(plant=("spirea-low", "holly-japanese")[i % 2], position=t["at"], rotation=i * 70, scale=t["height"] / (0.9, 1.6)[i % 2]) for i, t in enumerate(q for q in T["near"] if q["height"] <= 3)])
if not lit: cfg["lamps"] = {}
for m in bpy.data.materials:                                            # smooth pictures far away, as in the browser
    for n in m.node_tree.nodes if m.node_tree else ():
        if n.type == "TEX_IMAGE": n.interpolation = "Linear"
s = bpy.context.scene; s.render.engine = "CYCLES"
if GPU: use_gpu()
else: s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = 10
L = Lights(cfg); s.cycles.samples = N; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 6; s.cycles.diffuse_bounces = 3; s.cycles.transparent_max_bounces = 64
s.render.resolution_x, s.render.resolution_y = SIZE, SIZE * 9 // 16; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; cam.data.sensor_fit = "VERTICAL"; cam.data.clip_start = 0.05; cam.data.clip_end = 600
out = ROOT / "build/frames/street"; out.mkdir(exist_ok=True)
for a in shots:
    name, rest = a.split("="); path, _, tail = rest.partition("@"); fov, _, time = tail.partition(":"); time = time or "midday"; e, t = ([float(v) for v in p.split(",")] for p in path.split(">"))
    cam.location = e; cam.rotation_euler = (Vector(t) - Vector(e)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(float(fov or 50)); L.off(); L.sky(time); L.sunlight(time)
    if time in ("evening", "night") and lit: L.lamp("windows", 1, tint=True)
    s.view_settings.exposure = math.log2(cfg["times"][time]["exposure"]["out"]); s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 92; s.render.filepath = str(out / f"{name}.jpg"); bpy.ops.render.render(write_still=True); print("shot", name, time, flush=True)
