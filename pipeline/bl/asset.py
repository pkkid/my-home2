"""Builds one asset from assets/<id>/build.py, checks it, and photographs it.

    pipeline/run.sh asset <id> [--no-photos] [--view name=ex,ey,ez>tx,ty,tz@fov ...] [--samples 96]

Writes build/assets/<id>/: asset.blend (what rooms use), asset.glb, sheet.png (six standard views), and view-<name>.png.
"""
import argparse, fcntl, importlib.util, json, math, pathlib, sys
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import area_tri
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import ROOT, export_glb, material, outward, material_spec, reset, srgb, use_gpu, world_uv

ap = argparse.ArgumentParser(); ap.add_argument("id"); ap.add_argument("--no-photos", action="store_true"); ap.add_argument("--view", action="append", default=[]); ap.add_argument("--samples", type=int, default=96); ap.add_argument("--only-views", action="store_true"); ap.add_argument("--shut", action="store_true", help="photograph shades and curtains closed"); ap.add_argument("--ajar", action="store_true", help="photograph it with all doors and drawers open")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
HOME, OUT = ROOT / "assets" / A.id, ROOT / "build/assets" / A.id; OUT.mkdir(parents=True, exist_ok=True)
spec = json.loads((HOME / "asset.json").read_text()); bad = []
def fail(text): bad.append(text); print("PROBLEM", text)

reset()
if spec.get("source") == "blend":
    bpy.ops.wm.open_mainfile(filepath=str(HOME / f"{A.id}.blend"))
else:
    s = importlib.util.spec_from_file_location("asset_build", HOME / "build.py"); m = importlib.util.module_from_spec(s); sys.path.insert(0, str(HOME)); s.loader.exec_module(m); m.build()
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type == "MESH" and o.get("role") != "glass" and o.data.polygons and (n := outward(o)): print(f"  turned {n} shapes of {o.name} that were built inside out")
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in list(bpy.data.objects):
    if o.type not in ("MESH", "EMPTY"): fail(f"{o.name} is a {o.type}, only meshes and empties belong in an asset")
for o in meshes:
    if o.modifiers: fail(f"{o.name} still has modifiers, apply them")
    if any(abs(v - 1) > 1e-4 for v in o.scale): fail(f"{o.name} is scaled, apply it")
    if not o.data.materials or None in list(o.data.materials): fail(f"{o.name} has no material")
    if o.get("role") not in ("shell", "dynamic", "glass", "mirror", "light"): fail(f"{o.name} has role {o.get('role')}")
    if not o.data.uv_layers: world_uv(o)
    o.data.uv_layers[0].name = "UVMap"
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a)
    if not np.isfinite(a).all(): fail(f"{o.name} has broken points")
    thin = sum(p.area < 1e-10 for p in o.data.polygons)
    if thin > 0.02 * len(o.data.polygons): fail(f"{o.name} has {thin} faces with no area")

# Size: the box around everything at rest, against the real size.
pts = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes]); lo, hi = pts.min(0), pts.max(0); size = hi - lo
want = spec["size"]; tol = spec.get("size_tolerance", 0.012)
print(f"{A.id}: size {size.round(3).tolist()} wanted {want}, from {lo.round(3).tolist()} to {hi.round(3).tolist()}")
for k, axis in enumerate(("width", "depth", "height")):
    if abs(size[k] - want[k]) > max(tol, want[k] * 0.01): fail(f"{axis} is {size[k]:.3f}, should be {want[k]:.3f}")
if spec.get("origin", "floor") == "floor":
    if abs(lo[2]) > 0.004: fail(f"the underside is at {lo[2]:.3f}, not 0")
    if max(abs((lo + hi)[:2] / 2)) > 0.02: fail(f"the middle is at {((lo + hi)[:2] / 2).round(3).tolist()}, not 0, 0")
if spec.get("origin") == "wall" and abs((lo + hi)[2] / 2) > 0.3 * size[2]: fail(f"says origin wall, the middle of the back, but reaches from {lo[2]:.3f} to {hi[2]:.3f}. It would hang too high. Say custom and give it a mount")

tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons); budget = spec["budget"]["triangles"]
used = sorted({m.name for o in meshes for m in o.data.materials})
print(f"  {len(meshes)} meshes, {tris} triangles of {budget}, materials: {', '.join(used)}")
if tris > budget: fail(f"{tris} triangles, the budget is {budget}")
for mid in used:
    ms = material_spec(mid)
    if not ms.get("license") and ms.get("files"): fail(f"material {mid} has no license")
for o in meshes:                                           # how big textures appear, to catch stretched wood and giant weave
    uv, me = o.data.uv_layers[0], o.data; ratio = []; hung = me.attributes.get("_SHUT")      # cloth that is folded up shows its true size when it hangs
    for p in list(me.polygons)[:: max(1, len(me.polygons) // 400)]:
        su, sv = material_spec(me.materials[p.material_index].name).get("size_m", [1, 1])
        q = [(uv.data[i].uv.x * su, uv.data[i].uv.y * sv) for i in p.loop_indices]; area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2
        real = area_tri(*(hung.data[i].vector for i in p.vertices[:3])) * (2 if len(p.vertices) == 4 else 1) if hung else p.area
        if real > 1e-7: ratio.append(math.sqrt(area / real))
    has = any(material_spec(m.name).get("files") for m in me.materials)
    if has and ratio and not 0.6 < np.median(ratio) < 1.6: fail(f"{o.name}: textures appear {np.median(ratio):.2f} times their real size (uv units times size_m must be meters)")
names = {o.name for o in bpy.data.objects}
for n in spec.get("covers", {}).get("parts", []):
    if n not in names or "_SHUT" not in bpy.data.objects[n].data.attributes: fail(f"{n} should close, but does not exist or has no closed pose")
for part in spec.get("moving", []):
    if part["object"] not in names: fail(f"moving part {part['object']} does not exist")

bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "asset.blend")); export_glb(OUT / "asset.glb", list(bpy.data.objects))

if A.shut:
    from bl.covers import shut
    for o in meshes: shut(o, True)
    pts = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes]); lo, hi = pts.min(0), pts.max(0); size = hi - lo
if A.ajar:
    for part in spec.get("moving", []):
        if part["type"] not in ("hinge", "slide") or not any(part["object"] in q["parts"] for q in spec.get("opens", [])): continue
        o = bpy.data.objects[part["object"]]; way = Vector(part["axis"]); by = Matrix.Translation(way * part["travel"]) if part["type"] == "slide" else Matrix.Rotation(math.radians(part["travel"]), 4, way); m = o.matrix_world.copy(); at = Matrix.Translation(m.translation); o.matrix_world = at @ by @ at.inverted() @ m
if not A.no_photos:
    lock = open(ROOT / "build/gpu.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)      # one render or bake at a time
    use_gpu(); s = bpy.context.scene
    s.cycles.samples = A.samples; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.denoising_use_gpu = True; s.cycles.max_bounces = 10
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = 0
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.82, 0.9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    mid, r = Vector(((lo + hi) / 2).tolist()), float(np.linalg.norm(size)) / 2
    def area(at, power, side, color):
        l = bpy.data.lights.new("a", "AREA"); l.size = side; l.energy = power; l.color = color; o = bpy.data.objects.new("a", l); s.collection.objects.link(o); o.location = at; o.rotation_euler = (mid - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    area(mid + Vector((-2.2, -2.4, 2.6)) * r * 1.3, 160 * r * r, 1.6 * r, (1, 0.95, 0.88)); area(mid + Vector((2.8, -1.2, 1.4)) * r * 1.3, 60 * r * r, 2.4 * r, (0.88, 0.94, 1)); area(mid + Vector((0.6, 2.8, 2.2)) * r * 1.3, 80 * r * r, 1.4 * r, (1, 1, 1))
    g = bpy.data.materials.new("studio"); b = g.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.36, 0.35, 0.34, 1); b.inputs["Roughness"].default_value = 0.6
    z = lo[2] - (0 if spec.get("origin", "floor") == "floor" else 0.4 * r + 0.02); me = bpy.data.meshes.new("floor"); k = 60 * r; me.from_pydata([(-k, -k, z), (k, -k, z), (k, k, z), (-k, k, z)], [], [(0, 1, 2, 3)]); me.materials.append(g); f = bpy.data.objects.new("floor", me); s.collection.objects.link(f)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; s.render.image_settings.file_format = "PNG"
    for n in [m.node_tree.nodes.get("EMIT") for m in bpy.data.materials if m.node_tree]:
        if n: n.inputs["Strength"].default_value = 1.6; n.inputs["Color"].default_value = (*srgb("#ffd9b0"), 1)
    def shoot(path, eye, target, fov, res):
        s.render.resolution_x, s.render.resolution_y = res; cam.location = eye; cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(fov); cam.data.clip_start = 0.005; s.render.filepath = str(path); bpy.ops.render.render(write_still=True)
    d = r / math.tan(math.radians(17)) * 1.02
    if not A.only_views:
        for name, a, e in (("front", 0, 8), ("front-left", -38, 22), ("front-right", 40, 22), ("side", 90, 8), ("back", 145, 20), ("top", 15, 62)):
            a, e = math.radians(a), math.radians(e); shoot(OUT / f"std-{name}.png", mid + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d, mid, 34 * 1.15, (760, 640))
        ims = [bpy.data.images.load(str(OUT / f"std-{n}.png")) for n in ("front", "front-left", "front-right", "side", "back", "top")]; px = []
        for im in ims: a = np.empty(760 * 640 * 4, np.float32); im.pixels.foreach_get(a); px.append(a.reshape(640, 760, 4))
        sheet = np.concatenate([np.concatenate(px[3:], 1), np.concatenate(px[:3], 1)], 0); im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0]); im.pixels.foreach_set(sheet.ravel()); im.filepath_raw = str(OUT / "sheet.png"); im.file_format = "PNG"; im.save()
    for v in A.view:
        name, rest = v.split("="); path, _, fov = rest.partition("@"); e, t = ([float(x) for x in p.split(",")] for p in path.split(">")); shoot(OUT / f"view-{name}.png", e, t, float(fov or 45), (1280, 860))
print(f"{A.id}: {len(bad)} problems"); sys.exit(1 if bad else 0)
