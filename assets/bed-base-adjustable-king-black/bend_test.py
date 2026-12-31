"""Puts the finished bed together and bends it with the rule in bend.py, the way the web app does, then takes a picture of it flat, with the head up, and with
head and knees up. Also measures that nothing tears: how far edges get longer, and whether anything ends up below the floor or behind the wall.
Build the seven bed assets first. Run: pipeline/capped.sh 5 .tools/blender/blender -b --factory-startup -P assets/bed-base-adjustable-king-black/bend_test.py [-- samples]
Pictures: build/assets/bed-base-adjustable-king-black/bend-flat.png, bend-head.png, bend-both.png"""
import math, pathlib, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
from bend import bend_points
SAMPLES = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 48
# where everything lies, in bed coordinates: x, y, height of the underside above the floor, degrees
BED = [("bed-base-adjustable-king-black", 0, 0, 0, 0), ("mattress-king-bending", 0, 0, .33, 0), ("duvet-gray-pintuck", .0171, -.3356, .0443, 0), ("throw-gray-plush", .1342, -.6957, .1892, 0),
       ("pillow-white-king", -.49, .88, .59, 1), ("pillow-white-king", .50, .885, .59, -2), ("pillow-sham-gray-pintuck", -.49, .635, .618, 3), ("pillow-sham-gray-pintuck", .50, .63, .618, -4)]
STATES = {"flat": (0, 0), "head": (55, 0), "both": (55, 25)}

bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; parts = []
for name, x, y, z, turn in BED:
    with bpy.data.libraries.load(str(ROOT / f"build/assets/{name}/asset.blend")) as (src, dst): dst.objects = src.objects
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for o in dst.objects:
        if o.type != "MESH": continue
        s.collection.objects.link(o); bpy.context.view_layer.update(); w = M @ o.matrix_world; o.data = o.data.copy(); o.data.transform(w); o.parent = None; o.matrix_world = Matrix()
        c = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", c); e = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", e)
        if "custom_normal" in o.data.attributes: o.data.attributes.remove(o.data.attributes["custom_normal"])          # normals follow the bent shape
        parts.append((name, o, c.reshape(-1, 3), e.reshape(-1, 2)))


def surface(verts, color, rough):
    g = bpy.data.materials.new("g"); g.use_nodes = True; b = g.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    me = bpy.data.meshes.new("plane"); me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.materials.append(g); s.collection.objects.link(bpy.data.objects.new("plane", me))


def lamp(at, power, size, color):
    l = bpy.data.lights.new("l", "AREA"); l.size = size; l.energy = power; l.color = color; o = bpy.data.objects.new("l", l); s.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector((0, 0, .4)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


surface([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], (.16, .10, .07), .5); surface([(-9, 1.06, 0), (9, 1.06, 0), (9, 1.06, 6), (-9, 1.06, 6)], (.55, .54, .52), .8)
lamp((3.4, -1.2, 1.7), 170, 1.7, (.86, .93, 1)); lamp((-2.6, -2.6, 2.6), 60, 1.2, (1, .88, .74)); w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.8, .85, .9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .35
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; cam.location = (-3.1, -2.6, 1.65); cam.rotation_euler = (Vector((-.05, .05, .42)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(42)
s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = SAMPLES; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = 1000, 750; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
bad = 0                                                     # the sides of the duvet that hang past the back hinge open like a fan, up to 1.6 times
for state, (back, leg) in STATES.items():
    for name, o, rest, edges in parts:
        P = rest if o.name.startswith("frame") else bend_points(rest, back, leg); o.data.vertices.foreach_set("co", P.ravel()); o.data.update()
        a, b = (np.linalg.norm(q[edges[:, 0]] - q[edges[:, 1]], axis=1) for q in (rest, P)); long = a > .004; r = (b[long] / a[long]) if long.any() else np.ones(1); low, wall = P[:, 2].min(), P[:, 1].max()
        note = [t for t, c in ((f"stretched {r.max():.2f}", r.max() > 1.75), (f"squeezed {r.min():.2f}", r.min() < .15), (f"below the floor {low:.3f}", low < -.002), (f"behind the wall {wall:.3f}", wall > 1.06)) if c]; bad += len(note)
        print(f"{state:5} {name:34} {o.name:14} edges {r.min():.2f} to {r.max():.2f}, lowest {low:.3f}, farthest back {wall:.3f}", *(["PROBLEM"] + note if note else []))
    s.render.filepath = str(ROOT / f"build/assets/bed-base-adjustable-king-black/bend-{state}.png"); bpy.ops.render.render(write_still=True)
print(f"bend test: {bad} problems")
