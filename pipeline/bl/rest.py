"""Lets pillows fall against what they lean on, and writes where they come to rest into the layout: position, rotation, tilt, and roll.

    pipeline/run.sh rest <room> [pillow id ...]

Every item whose name starts with the name of a sofa, chair, or bed followed by "-pillow" leans on that piece, or on the one named in "on". Pillows are dropped from
just in front of the back, in the order of the layout, so a pillow can also lean on the one before it."""
import json, math, pathlib, re, sys
import bpy
from mathutils import Matrix, Vector
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "pipeline"))
args = sys.argv[sys.argv.index("--") + 1:]; path = ROOT / "house/layout" / f"{args[0]}.json"; layout = json.loads(path.read_text()); items = {i["id"]: i for i in layout["items"]}
SOFT, FRICTION, LEAN = 0.013, 1.0, 26                  # how far cloth and filling give way, and how far a pillow should lean back


def pose(i): return Matrix.Translation(i["position"]) @ Matrix.Rotation(math.radians(i.get("rotation", 0)), 4, "Z") @ Matrix.Rotation(-math.radians(i.get("tilt", 0)), 4, "X") @ Matrix.Rotation(math.radians(i.get("roll", 0)), 4, "Y")


def mesh(asset):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ROOT / f"build/assets/{asset}/asset.glb")); new = [o for o in bpy.data.objects if o not in old]; bpy.context.view_layer.update(); V, F = [], []
    for o in new:
        if o.type == "MESH": k = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[k + i for i in p.vertices] for p in o.data.polygons]
    for o in new: bpy.data.objects.remove(o)
    return V, F


def used(V, F): ids = sorted({i for f in F for i in f}); new = {i: k for k, i in enumerate(ids)}; return [V[i] for i in ids], [[new[i] for i in f] for f in F]


def body(name, V, F, kind, shape):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body; b.collision_shape = shape; b.friction = FRICTION; b.restitution = 0; b.use_margin = True; b.collision_margin = 0.001; o.select_set(False)
    if kind == "ACTIVE": b.mass = 0.7; b.linear_damping = 0.35; b.angular_damping = 0.6
    return o


done = {}
for pid in [i for i in items if "-pillow" in i and (len(args) < 2 or i in args[1:])]:
    item = items[pid]; base = item.get("on") or pid.split("-pillow")[0]; on = items[base]; leans = lambda q: "-pillow" in q and (items[q].get("on") or q.split("-pillow")[0]) == base; found = []; before = item["position"]; meshes = {q: (mesh(items[q]["asset"]), pose(items[q])) for q in items if q == base or (leans(q) and list(items).index(q) < list(items).index(pid))}; V, F = mesh(item["asset"])
    turn = item["rotation"] if item["rotation"] % 90 or "tilt" in item else on["rotation"]; front = Matrix.Rotation(math.radians(on["rotation"]), 3, "Z") @ Vector((0, -1, 0)); mid = sum(V, Vector()) / len(V)
    size = [max(v[k] for v in V) - min(v[k] for v in V) for k in range(3)]; small = Matrix.Diagonal([1 - 2 * SOFT / s for s in size])
    near = Vector(before) + Vector((0, 0, 0.2)); meshes = {q: ([m @ x for x in v], f) for q, ((v, f), m) in meshes.items()}; meshes = {q: (v, [p for p in f if (v[p[0]] - near).length < 0.55]) for q, (v, f) in meshes.items()}      # only what the pillow can touch
    for off in (0.10, 0.06, 0.03, 0, -0.03, -0.06, -0.10):      # how far in front of its place it is let go
        bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; bpy.ops.rigidbody.world_add(); S.rigidbody_world.substeps_per_frame = 12; S.rigidbody_world.solver_iterations = 20
        for q, (v, f) in meshes.items(): body(q, *used(v, f), "PASSIVE", "MESH")
        o = body("pillow", [small @ (v - mid) for v in V[::7]], [], "ACTIVE", "CONVEX_HULL"); start = {"rotation": turn, "tilt": 16, "position": [*(Vector(before) + front * off + Vector((0, 0, 0.04)))]}; o.matrix_world = pose(start) @ Matrix.Translation(mid)
        S.frame_end = 90; S.rigidbody_world.point_cache.frame_end = 90

        for f in range(1, 91): S.frame_set(f)
        end = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy(); R = end.to_3x3().normalized(); at = end.translation - R @ mid
        up, side, fwd = R @ Vector((0, 0, 1)), R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)); tilt, spin, roll = math.asin(max(-1, min(1, -fwd.z))), math.atan2(-fwd.x, fwd.y), math.atan2(-side.z, up.z)      # R = Rz(spin) Rx(-tilt) Ry(roll)
        lean = math.degrees(tilt) + 10; found.append((abs(lean - LEAN) + 2 * abs(math.degrees(roll)) + 60 * max(0, before[2] - at.z - 0.10) + 200 * max(0, at.z - before[2] - 0.05), lean, off, at, math.degrees(spin) % 360, math.degrees(tilt), math.degrees(roll)))
    print("   tried", pid, [(f[2], round(f[1]), round(f[6]), round(f[3].z - before[2], 2)) for f in found])
    _, lean, _, at, spin, tilt, roll = min(found, key=lambda f: f[0]); item.update(position=[round(v, 3) for v in at], rotation=round(spin, 1), tilt=round(tilt, 1), roll=round(roll, 1)); done[pid] = item
    print("RESTS", pid, item["position"], "turn", item["rotation"], "leans", round(lean, 1), "roll", item["roll"], "moved", [round(a - b, 2) for a, b in zip(item["position"], before)])
text = path.read_text()                                 # only these numbers change, so the rest of the file keeps its form
for pid, i in done.items():
    a = text.index(f'"id": "{pid}"'); b = text.index('"size"', a); part = re.sub(r'\n\s*"(tilt|roll)": [^\n]*', "", text[a:b])
    part = re.sub(r'"position": \[.*?\]', '"position": [\n    ' + ",\n    ".join(map(str, i["position"])) + "\n   ]", part, flags=re.S); part = re.sub(r'"rotation": [\d.]+', f'"rotation": {i["rotation"]},\n   "tilt": {i["tilt"]},\n   "roll": {i["roll"]}', part); text = text[:a] + part + text[b:]
path.write_text(text)
