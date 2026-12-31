"""Renders the pictures in the three small frames around the foyer mirror: the four characters of the game in scenes of their own. Nobody real is shown.

    .tools/blender/blender -b --factory-startup --python-exit-code 1 -P assets/art-kit/family.py -- [1 2 3] [--draft <folder>]

Run it again whenever the characters change (assets/people/). It writes materials/art-foyer-frame-1 to -3. After that build the three assets of the same names
and the room `hall`. --draft makes quick pictures in a folder of your choice and leaves materials/ alone. The plants must have been grown (build/plants).
"""
import fcntl, importlib.util, json, math, pathlib, struct, sys, types
import bpy, numpy as np
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]; PEOPLE = ROOT / "assets/people"; sys.path[:0] = [str(ROOT / "pipeline"), str(PEOPLE)]
from bl.common import material, reset, use_gpu
from bl.plants import load as plant
sys.modules["body"] = types.SimpleNamespace(WEIGHTS={}, EYE=())      # only the painters need the real one
from pose import FRONT, UP, X, Rig, turn
from rig import IX

PPM = 2048; SOFT = {"all": (16, 22, 14), "thumb": (2, 10, 10), "fan": 1}; C = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])      # from the axes of glTF to those of Blender
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


# ---------------------------------------------------------------- the characters

def read(path):
    """The parts of a character: points, normals, triangles, and which bones hold them."""
    raw = path.read_bytes(); n = struct.unpack("<I", raw[12:16])[0]; g = json.loads(raw[20:20 + n]); data = raw[28 + n:]; T = {5126: "<f4", 5121: "u1", 5123: "<u2", 5125: "<u4"}; K = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
    def get(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; t = np.dtype(T[a["componentType"]]); k = K[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); step = v.get("byteStride", t.itemsize * k)
        out = np.ndarray((a["count"], k), t, data, o, (step, t.itemsize)).astype(np.float64); return out / 255 if a.get("normalized") else out
    inv = get(g["skins"][0]["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); four = np.eye(4); four[:3, :3] = C; M = np.array([four @ np.linalg.inv(m) for m in inv]); parts = {}
    for m in g["meshes"]:
        q = m["primitives"][0]; a = {k: get(i) for k, i in q["attributes"].items()}; a["POSITION"], a["NORMAL"] = a["POSITION"] @ C.T, a["NORMAL"] @ C.T; a["TRIS"] = get(q["indices"]).astype(int).reshape(-1, 3); a["material"] = g["materials"][q["material"]]["name"]; parts[m["name"]] = a
    return M, parts, g["nodes"][0]["extras"]


def pieces(tris, n, at):
    """Which connected piece every point belongs to. Points at the same place count as one, because seams of the pictures split them."""
    _, same = np.unique(np.round(at, 5), axis=0, return_inverse=True); same = same.ravel(); own = np.arange(same.max() + 1); t = same[tris]
    while True:
        low = own[t].min(1); new = own.copy(); [np.minimum.at(new, t[:, i], low) for i in range(3)]; new = new[new]
        if (new == own).all(): return own[same]
        own = new


def mesh(name, P, N, T, uv, mat, colors=None):
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], T.tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(T), bool)); me.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv[T.ravel()].astype(np.float32).ravel())
    for k, v in (colors or {}).items(): me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel())
    me.normals_split_custom_set_from_vertices(N.tolist()); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); return m, t.nodes.new, t.links.new


def picture(N, path, data=False):
    t = N("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(path), check_existing=True)
    if data: t.image.colorspace_settings.name = "Non-Color"
    return t


def dressed(name, hair):
    """The look of one part, close to what people.ts does."""
    m, N, link = nodes(name); out, p = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"); folder = ROOT / "materials" / name
    if name == "skin-cornea":
        clear, shine, f, mix = N("ShaderNodeBsdfTransparent"), N("ShaderNodeBsdfGlossy"), N("ShaderNodeFresnel"), N("ShaderNodeMixShader"); shine.inputs["Roughness"].default_value = 0.04; link(f.outputs[0], mix.inputs[0]); link(clear.outputs[0], mix.inputs[1]); link(shine.outputs[0], mix.inputs[2]); link(mix.outputs[0], out.inputs[0]); return m
    if name == "hair-strands":
        t, a, sep, one, two, all_, tint = picture(N, folder / "strands.png", True), N("ShaderNodeAttribute"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeVectorMath"); a.attribute_name = "own"; s2 = N("ShaderNodeSeparateColor"); link(t.outputs[0], s2.inputs[0]); link(a.outputs["Vector"], sep.inputs[0])
        one.operation = two.operation = "MULTIPLY_ADD"; link(s2.outputs[0], one.inputs[0]); one.inputs[1].default_value, one.inputs[2].default_value = 1.7, 0.35; link(sep.outputs[1], two.inputs[0]); two.inputs[1].default_value, two.inputs[2].default_value = 1.4, 0.3; all_.operation = "MULTIPLY"; link(one.outputs[0], all_.inputs[0]); link(two.outputs[0], all_.inputs[1])
        c = [int(hair[i:i + 2], 16) / 255 for i in (1, 3, 5)]; tint.operation = "SCALE"; tint.inputs[0].default_value = [v / 12.92 if v < 0.04 else ((v + 0.055) / 1.055) ** 2.4 for v in c]; link(all_.outputs[0], tint.inputs["Scale"]); link(tint.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.42
        cut, hole, mix = N("ShaderNodeMath"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"); cut.operation = "GREATER_THAN"; cut.inputs[1].default_value = 0.42; link(t.outputs[1], cut.inputs[0]); link(cut.outputs[0], mix.inputs[0]); link(hole.outputs[0], mix.inputs[1]); link(p.outputs[0], mix.inputs[2]); link(mix.outputs[0], out.inputs[0]); return m
    c, r, n, nm = picture(N, folder / "color.jpg"), picture(N, folder / "roughness.jpg", True), picture(N, folder / "normal.jpg", True), N("ShaderNodeNormalMap"); link(r.outputs[0], p.inputs["Roughness"]); link(n.outputs[0], nm.inputs["Color"]); link(nm.outputs[0], p.inputs["Normal"])
    if name.startswith("skin"): link(c.outputs[0], p.inputs["Base Color"]); p.inputs["Subsurface Weight"].default_value = 0.12; p.inputs["Subsurface Radius"].default_value = (0.012, 0.004, 0.002)
    else:      # dyed cloth keeps its light and dark. "dye" is black where the cloth keeps its own color
        a, gray, dye, some, mix = N("ShaderNodeAttribute"), N("ShaderNodeRGBToBW"), N("ShaderNodeVectorMath"), N("ShaderNodeVectorMath"), N("ShaderNodeMix"); a.attribute_name = "dye"; dye.operation = "SCALE"; some.operation = "LENGTH"; mix.data_type = "RGBA"; s = {i.identifier: i for i in mix.inputs}
        on = N("ShaderNodeMath"); on.operation = "GREATER_THAN"; on.inputs[1].default_value = 0.001; link(a.outputs["Vector"], some.inputs[0]); link(some.outputs["Value"], on.inputs[0]); link(c.outputs[0], gray.inputs[0]); link(a.outputs["Vector"], dye.inputs[0]); link(gray.outputs[0], dye.inputs["Scale"]); link(on.outputs[0], s["Factor_Float"]); link(c.outputs[0], s["A_Color"]); link(dye.outputs[0], s["B_Color"]); link(next(o for o in mix.outputs if o.type == "RGBA"), p.inputs["Base Color"]); p.inputs["Sheen Weight"].default_value = 0.15
    link(p.outputs[0], out.inputs[0]); return m


def person(who, outfit, at, pose, size=1.0, head=1.0, yaw=0.0, lean=0.0, dye=None, eyes=False):
    """One character. size makes a younger one of a teenager, together with a larger head. dye: a color for what is worn above the hips.
    at: where the feet stand, or with eyes=True where the middle between the eyes is."""
    M, parts, facts = read(PEOPLE / (f"outfits/{who}-{outfit}.glb" if outfit else f"{who}.glb")); base = json.loads((PEOPLE / "outfits/outfits.json").read_text())[who][outfit]; rig = Rig(M); p = pose(rig); W = rig.place(*rig.solve(p)); S = rig.skin(W)
    if head != 1:
        c = W[IX["neck"], :3, 3] * 0.5 + W[IX["head"], :3, 3] * 0.5; G = np.eye(4); G[:3, :3] *= head; G[:3, 3] = c * (1 - head)
        for b in ("head", "eye_l", "eye_r", "lid_l", "lid_r"): S[IX[b]] = G @ S[IX[b]]
    R = turn(UP, yaw) @ turn(-FRONT, lean)
    if eyes: at = np.asarray(at, float) - R @ (((S[IX["head"]] @ M[IX["eye_l"]] + S[IX["head"]] @ M[IX["eye_r"]]) / 2)[:3, 3] * size)
    for k, a in parts.items():
        A = (S[a["JOINTS_0"].astype(int)] * a["WEIGHTS_0"][..., None, None]).sum(1); P = np.einsum("nij,nj->ni", A[:, :3, :3], a["POSITION"]) + A[:, :3, 3]; N = np.einsum("nij,nj->ni", A[:, :3, :3], a["NORMAL"]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); uv = a["TEXCOORD_0"] * [1, -1] + [0, 1]; extra = {}
        if k == "cloth":
            own = pieces(a["TRIS"], len(P), a["POSITION"]); z = a["POSITION"][:, 2]; hip, neck = M[IX["hips"], 2, 3], M[IX["head"], 2, 3]; paint = np.zeros((len(P), 3))
            if dye:
                for i in np.unique(own):
                    s = own == i
                    if hip * 1.08 < z[s].mean() < neck: paint[s] = dye
            extra["dye"] = paint
        if k == "hair": extra["own"] = a["COLOR_0"][:, :3]
        name = a["material"]; name = base.get("skin", name) if k == "skin" else f"{name}-{outfit}" if k == "cloth" and outfit else name; key = f"{name}-{who}" if k == "hair" else name; mesh(f"{who}-{k}", (P * size) @ R.T + np.asarray(at, float), N @ R.T, a["TRIS"], uv, bpy.data.materials.get(key) or named(dressed(name, facts["hair"]), key), extra)
    return lambda b: (W[IX[b], :3, 3] * size) @ R.T + np.asarray(at, float)
def named(m, key): m.name = key; return m


# ---------------------------------------------------------------- poses, all in the size of the character

def arm(at, point, back, pole=(0.5, 0.4, -0.6), shrug=(0, 0)): return {"at": np.array(at, float), "in": "world", "point": unit(point), "back": unit(back), "pole": pole, "mirror": False, "shrug": shrug}
def flat(x, y, yaw=8, out=8): return lambda r, k: dict(at=np.array([k * x, y, r.ankle]), yaw=yaw, out=out)
def down(x, y, z=0.09): return lambda r, k: dict(at=np.array([k * x, y, z]), turn=turn(X, 150), pole=unit(FRONT * 0.5 - UP + X * k * 0.12))      # a knee on the ground, the foot behind on its toes


def pose(legs, high=None, arms=None, move=(0, 0), **more):
    """high: how far the hips are above the ground, or None for standing."""
    def made(r):
        p = {"leg_l": legs[0](r, 1), "leg_r": legs[1](r, -1), "move": np.array([move[0], move[1], (0 if high is None else high - r.hip[2])]), "level": 0.7, "fingers_l": SOFT, "fingers_r": SOFT, "arm_l": dict(flex=6, side=10, bend=24, roll=-10, pron=24), "arm_r": dict(flex=6, side=10, bend=24, roll=-10, pron=24), **more}; p.update(arms or {}); return p
    return made


# ---------------------------------------------------------------- surroundings

def plain(name, color, rough=0.7, metal=0.0):
    m, N, link = nodes(name); p, out = N("ShaderNodeBsdfPrincipled"), N("ShaderNodeOutputMaterial"); p.inputs["Base Color"].default_value = (*color, 1); p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal; link(p.outputs[0], out.inputs[0]); return m


def put(me, at, yaw=0.0, size=1.0, tint=None):
    o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); o.location, o.rotation_euler, o.scale = at, (0, 0, math.radians(yaw)), [size] * 3
    if tint and "leaves" in me.name: o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = tinted(me.materials[0], tint)
    return o


def tinted(m, tint):
    """The same leaves in another color: autumn, or the blue of a spruce. Light and dark stay."""
    key = f"{m.name}-{tint}"; new = bpy.data.materials.get(key[:60])
    if new: return new
    new = m.copy(); new.name = key[:60]; t = new.node_tree
    for p in [n for n in t.nodes if n.type in ("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT")]:
        s = p.inputs["Base Color" if p.type == "BSDF_PRINCIPLED" else "Color"]; gray, mul = t.nodes.new("ShaderNodeRGBToBW"), t.nodes.new("ShaderNodeVectorMath"); mul.operation = "SCALE"; mul.inputs[0].default_value = tint; t.links.new(s.links[0].from_socket, gray.inputs[0]); t.links.new(gray.outputs[0], mul.inputs["Scale"]); t.links.new(mul.outputs[0], s)
    return new


def ground(size, color, bumps, seed=0, up=0.0):
    """A piece of land with soft hills, as a grid."""
    n = 160; x, y = np.meshgrid(np.linspace(-size, size, n), np.linspace(-size, size, n)); r = np.random.default_rng(seed); z = np.zeros_like(x)
    for wide, high in bumps: a, b, c, d = r.uniform(0, 6.28, 4); z += high * (np.sin(x / wide + a) * np.cos(y / wide * 1.3 + b) + 0.6 * np.sin((x + y) / wide * 0.8 + c) * np.cos((x - y) / wide + d))
    i = np.arange(n * n).reshape(n, n); T = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)]); P = np.stack([x, y, z + up], -1).reshape(-1, 3); return mesh("ground", P, np.tile([0, 0, 1.0], (len(P), 1)), T, P[:, :2], color)


def rock():
    """Gray granite with specks and pale lichen."""
    m, N, link = nodes("rock"); p, out, big, fine, ramp, mix, bump, co = N("ShaderNodeBsdfPrincipled"), N("ShaderNodeOutputMaterial"), N("ShaderNodeTexNoise"), N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB"), N("ShaderNodeMix"), N("ShaderNodeBump"), N("ShaderNodeNewGeometry")
    for t, s in ((big, 2.2), (fine, 26)): t.inputs["Scale"].default_value = s; t.inputs["Detail"].default_value = 9; t.inputs["Roughness"].default_value = 0.68; link(co.outputs["Position"], t.inputs["Vector"])
    e = ramp.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.36, (0.10, 0.10, 0.10, 1), 0.66, (0.52, 0.52, 0.50, 1); link(big.outputs[0], ramp.inputs[0]); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"; s = {i.identifier: i for i in mix.inputs}; s["Factor_Float"].default_value = 0.9; link(ramp.outputs[0], s["A_Color"]); link(fine.outputs[0], s["B_Color"])
    link(next(o for o in mix.outputs if o.type == "RGBA"), p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.9; bump.inputs["Distance"].default_value = 0.05; link(big.outputs[0], bump.inputs["Height"]); link(bump.outputs[0], p.inputs["Normal"]); link(p.outputs[0], out.inputs[0]); return m


def grass(box, count, high=0.075, seed=3, clear=()):
    """Single blades, bent and in many greens."""
    r = np.random.default_rng(seed); x, y = r.uniform(box[0], box[2], count), r.uniform(box[1], box[3], count); a = r.uniform(0, 6.28, count); h = high * r.uniform(0.5, 1.25, count); lean = h * r.uniform(0.1, 0.9, count); b = r.uniform(0, 6.28, count); w = 0.0022; o = np.stack([x, y, np.zeros(count)], -1); s = np.stack([np.cos(a), np.sin(a), 0 * a], -1) * w; d = np.stack([np.cos(b) * lean, np.sin(b) * lean, h], -1); mid = o + d * [0.35, 0.35, 0.6]
    P = np.stack([o - s, o + s, mid - s * 0.8, mid + s * 0.8, o + d], 1).reshape(-1, 3); k = np.arange(count)[:, None, None] * 5; T = (k + np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]])[None]).reshape(-1, 3); m, N, link = nodes("blades"); at, p, t, mix, out = N("ShaderNodeAttribute"), N("ShaderNodeBsdfPrincipled"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial"); at.attribute_name = "tone"; mix.inputs[0].default_value = 0.35; p.inputs["Roughness"].default_value = 0.55
    link(at.outputs["Vector"], p.inputs["Base Color"]); link(at.outputs["Vector"], t.inputs["Color"]); link(p.outputs[0], mix.inputs[1]); link(t.outputs[0], mix.inputs[2]); link(mix.outputs[0], out.inputs[0]); q = r.uniform(0, 1, count)[:, None]; c = np.array([0.05, 0.115, 0.022]) * (1 - q) + np.array([0.155, 0.22, 0.055]) * q; dry = r.uniform(0, 1, count) < 0.06; c[dry] = [0.28, 0.23, 0.10]
    return mesh("grass", P, np.tile([0, 0, 1.0], (len(P), 1)), T, P[:, :2], m, {"tone": np.repeat(c, 5, 0)})


def tube(points, r, mat):
    c = bpy.data.curves.new("tube", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new("BEZIER"); s.bezier_points.add(len(points) - 1)
    for b, q in zip(s.bezier_points, points): b.co = q; b.handle_left_type = b.handle_right_type = "AUTO"
    c.materials.append(mat); o = bpy.data.objects.new("tube", c); bpy.context.scene.collection.objects.link(o); return o


def strap(points, wide, thick, mat):
    o = tube(points, 0.5, mat); o.data.bevel_mode = "OBJECT"; q = bpy.data.curves.new("shape", "CURVE"); q.dimensions = "2D"; s = q.splines.new("POLY"); s.points.add(7); w, t = wide / 2, thick / 2
    for p, (x, y) in zip(s.points, ((-w, -t * .4), (-w * .9, -t), (w * .9, -t), (w, -t * .4), (w, t * .4), (w * .9, t), (-w * .9, t), (-w, t * .4))): p.co = (x, y, 0, 1)
    s.use_cyclic_u = True; b = bpy.data.objects.new("shape", q); bpy.context.scene.collection.objects.link(b); b.hide_render = True; o.data.bevel_object = b; return o


def bag(at, size, mat, yaw=0.0, soft=0.05):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at); o = bpy.context.object; o.scale = size; o.rotation_euler.z = math.radians(yaw); bpy.ops.object.transform_apply(location=False, rotation=False); b = o.modifiers.new("b", "BEVEL"); b.width = soft; b.segments = 6; o.data.materials.append(mat); [setattr(f, "use_smooth", True) for f in o.data.polygons]; return o


def basket(y):
    """Dark and tan straps, one over and one under, as on the seat of a wicker chair."""
    dark, tan = plain("strap-dark", (0.018, 0.012, 0.010), 0.5), plain("strap-tan", (0.42, 0.28, 0.15), 0.55); e = 0.0145; V, F, K = [], [], []
    for i in range(-38, 39):
        for j in range(-26, 27):
            over = (i + j) % 2; o = len(V)      # each crossing shows the strap on top as a small pillow
            for u in np.linspace(-1, 1, 5):
                for v in np.linspace(-1, 1, 5): a, b = (u, v) if over else (v, u); V.append((i * e + u * e * 0.49, y - 0.004 * (1 - a * a) - 0.0015 * (1 - b * b), j * e + v * e * 0.49))
            for a in range(4):
                for b in range(4): q = o + a * 5 + b; F.append((q, q + 5, q + 6, q + 1)); K.append(over)
    me = bpy.data.meshes.new("basket"); me.from_pydata(V, [], F); me.materials.append(dark); me.materials.append(tan); me.polygons.foreach_set("material_index", K); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); o = bpy.data.objects.new("basket", me); bpy.context.scene.collection.objects.link(o); return o


def light(at, to, power, side, color=(1, 1, 1)):
    l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color = power, side, color; o = bpy.data.objects.new("l", l); bpy.context.scene.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def sky(color, strength, sun=None):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*color, 1); b.inputs[1].default_value = strength
    if sun: l = bpy.data.lights.new("sun", "SUN"); l.energy, l.angle, l.color = sun[1], math.radians(sun[2]), sun[3]; o = bpy.data.objects.new("sun", l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = (-Vector(sun[0])).to_track_quat("-Z", "Y").to_euler()


def camera(at, to, wide, focus=None, stop=4.0, roll=0.0):
    c = bpy.data.cameras.new("c"); c.sensor_fit = "HORIZONTAL"; c.angle = math.radians(wide); o = bpy.data.objects.new("c", c); bpy.context.scene.collection.objects.link(o); q = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_matrix().to_4x4(); o.matrix_world = Matrix.Translation(at) @ q @ Matrix.Rotation(math.radians(roll), 4, "Z"); bpy.context.scene.camera = o
    if focus: c.dof.use_dof = True; c.dof.focus_distance = focus; c.dof.aperture_fstop = stop


# ---------------------------------------------------------------- the three pictures

def cushion():
    """Two children lie beside each other on a woven seat, seen from above. They are built upright, with the seat behind them."""
    basket(0.13)
    stand = (flat(0.1, 0), flat(0.1, 0))
    person("person-c", 7, (-0.116, -0.11, 0.035), pose(stand, head=(4, -2, 4), level=0), size=0.80, head=1.12, lean=4, dye=(2.3, 0.11, 0.10), eyes=True)
    person("person-d", 6, (0.102, -0.13, -0.050), pose(stand, head=(-4, 0, -12), level=0, arms={"arm_l": arm((0.235, 0.09, 1.42), (-0.5, 0.15, 0.85), (0.35, 0.9, 0.1), (0.9, 0, 0.35), (12, 0))}), size=0.82, head=1.12, lean=-14, eyes=True)
    sky((0.8, 0.88, 1.0), 0.35); light((-0.9, -1.6, 1.1), (0, 0, 0), 30, 1.0, (1, 0.95, 0.88)); light((1.2, -1.3, -0.2), (0, 0, 0), 9, 1.2); camera((0.0, -1.75, 0.01), (0.0, 0, 0.0), 22.5); return (0.178, 0.093), 0.55


def hike():
    """On a ledge of granite in autumn. The smallest one rides in a carrier."""
    ground(14, rock(), ((1.7, 0.035), (0.6, 0.012)), 4)
    blue, navy, metal, black = plain("nylon", (0.03, 0.16, 0.42), 0.6), plain("nylon-dark", (0.02, 0.03, 0.06), 0.6), plain("pole", (0.6, 0.62, 0.65), 0.3, 1.0), plain("web", (0.012, 0.012, 0.014), 0.6); stand = (flat(0.11, 0.02), flat(0.11, 0))
    person("person-a", 6, (-0.30, 0.16, 0), pose(stand, head=(0, 2, 3)), yaw=8)
    person("person-b", 7, (0.20, 0.10, 0), pose(stand, head=(0, 2, 7), arms={"arm_r": arm((-0.23, -0.34, 0.99), (-0.2, -0.7, -0.5), (-0.5, -0.35, 0.8), (-0.7, 0.3, -0.5))}), yaw=-8, lean=2, dye=(0.10, 0.10, 0.12))
    person("person-c", 5, (0.02, -0.33, 0), pose(stand, head=(0, -2, 0)), size=0.665, head=1.16)
    # The carrier: a seat of blue cloth on a light frame, high on the back of the tallest.
    sit = pose((lambda r, k: dict(at=np.array([k * 0.13, -0.30, 0.32]), yaw=5, out=20, pole=unit(FRONT + UP)),) * 2, high=0.62, head=(20, 6, 4)); person("person-d", 0, (-0.62, 0.50, 1.06), sit, size=0.50, head=1.22, yaw=12)
    bag((-0.60, 0.54, 1.27), (0.30, 0.24, 0.42), blue, 8, 0.07); bag((-0.62, 0.37, 1.40), (0.27, 0.05, 0.13), navy, 8, 0.024)
    for x in (-0.76, -0.44): tube([(x, 0.40, 1.62), (x, 0.42, 1.2), (x, 0.50, 0.78), (x, 0.74, 0.70)], 0.010, metal)
    tube([(-0.76, 0.40, 1.62), (-0.60, 0.36, 1.68), (-0.44, 0.40, 1.62)], 0.010, metal); tube([(-0.76, 0.74, 0.70), (-0.44, 0.74, 0.70)], 0.010, metal)
    bag((0.26, 0.36, 1.12), (0.30, 0.18, 0.46), blue, -8, 0.06)
    return dict(a=(-0.30, 0.16), b=(0.20, 0.10), black=black)


def hike_view(f):
    for x, y, y2 in ((-0.445, 0.02, 0.33), (-0.175, 0.055, 0.36)): strap([(x, y2, 1.40), (x, y2 - 0.13, 1.575), (x, y - 0.01, 1.47), (x, y - 0.045, 1.33), (x - 0.01 if x < -0.3 else x + 0.01, y - 0.03, 1.18), (x - 0.04 if x < -0.3 else x + 0.04, y + 0.09, 1.09)], 0.045, 0.012, f["black"])
    r = np.random.default_rng(8); autumn = [(2.6, 0.85, 0.12), (2.3, 1.35, 0.22), (1.9, 0.42, 0.10), (0.85, 1.05, 0.30), (0.7, 0.95, 0.25), (2.5, 1.1, 0.15)]; kinds = ["witch-hazel", "viburnum-a", "viburnum-b", "forsythia", "althea-open", "woods-shrub-a"]
    for i in range(34):
        x = -7 + 14 * (i % 17) / 16 + r.uniform(-.3, .3); y = (4.6 if i < 17 else 7.2) + r.uniform(-.5, .5)
        for me in plant(kinds[r.integers(len(kinds))]): put(me, (x, y, -0.1), r.uniform(0, 360), r.uniform(0.7, 1.05), autumn[r.integers(len(autumn))])
    for i in range(9):
        for me in plant(["spruce-norway-a", "spruce-norway-b", "woods-maple-a"][i % 3]): put(me, (-12 + 3 * i + r.uniform(-1, 1), 14 + r.uniform(-1, 2), -1), r.uniform(0, 360), 0.8, autumn[i % 6] if i % 3 == 2 else None)
    sky((0.62, 0.76, 1.0), 0.8, ((-0.55, -0.75, 0.75), 3.0, 4, (1, 0.93, 0.82))); camera((0.0, -3.4, 1.45), (-0.06, 0, 1.31), 36, 3.5, 2.6); return (0.178, 0.098), -0.15


def lawn():
    """Four people close together on the grass, with a dark spruce behind them."""
    ground(8, plain("soil", (0.035, 0.05, 0.015), 1.0), ((3, 0.0),)); grass((-1.6, -1.9, 1.6, 1.7), 260000)
    knees = lambda a=0.12, b=0.12: (down(a, 0.40), down(b, 0.42))
    person("person-a", 1, (0.06, 0.34, 0), pose(knees(), high=0.56, head=(0, 3, -3), arms={"arm_l": arm((0.36, -0.20, 0.80), (0.3, -0.6, -0.5), (0.2, -0.3, 0.9), (0.8, 0.3, -0.4)), "arm_r": arm((-0.36, -0.16, 0.74), (-0.3, -0.6, -0.5), (-0.2, -0.3, 0.9), (-0.8, 0.3, -0.4))}), yaw=0, dye=(2.2, 0.12, 0.17))
    person("person-b", 3, (-0.40, 0.12, 0), pose((down(0.10, 0.30), flat(0.13, -0.30)), high=0.42, move=(0, 0), spine=(0, 4, 0), head=(0, 2, 5), arms={"arm_l": arm((0.10, -0.34, 0.50), (-0.75, -0.5, -0.25), (0.1, -0.35, 0.9)), "arm_r": arm((-0.10, -0.36, 0.555), (0.8, -0.45, -0.2), (0, -0.3, 0.95), (-0.5, 0.4, -0.6))}), yaw=14, dye=(0.36, 0.31, 0.27))
    person("person-c", 7, (0.50, 0.10, 0), pose((down(0.10, 0.42), flat(0.12, -0.33, 4, 0)), high=0.52, spine=(0, 12, -4), head=(0, -4, -6), arms={"arm_r": arm((-0.16, -0.40, 0.605), (0.35, -0.85, -0.25), (-0.1, -0.25, 0.95), (-0.7, 0.2, -0.5)), "arm_l": arm((0.05, -0.42, 0.62), (-0.85, -0.4, -0.1), (0.05, -0.2, 0.97), (0.7, 0.2, -0.5))}), yaw=-24)
    side = lambda r, k: dict(at=np.array([0.02, -0.34, 0.07]), turn=turn(-FRONT, k * 55) @ turn(UP, -k * 40), pole=unit(X * k + FRONT * 0.5 + UP * 0.12), out=0)
    person("person-d", 2, (-0.10, -0.36, 0), pose((flat(0.12, -0.40, 6, 4), side), high=0.13, spine=(0, 14, 0), head=(0, -8, 3), arms={"arm_l": arm((0.10, -0.42, 0.44), (-0.5, -0.7, -0.35), (0.3, -0.2, 0.9), (0.8, 0.1, -0.3)), "arm_r": arm((-0.10, -0.42, 0.20), (0.35, -0.6, -0.7), (-0.4, -0.7, 0.4), (-0.8, 0.2, -0.3))}), size=0.95, head=1.04, yaw=4)
    for x, y, t, s, k in ((-1.5, 2.9, 20, .42, "a"), (0.3, 3.2, 140, .45, "b"), (1.9, 2.9, 250, .42, "a"), (-3.0, 4.2, 80, .5, "b"), (3.4, 4.2, 300, .5, "a"), (1.1, 4.4, 10, .55, "a"), (-0.8, 4.4, 190, .55, "b")):
        for me in plant(f"spruce-norway-{k}"): put(me, (x, y, -0.35), t, s, (0.62, 0.95, 1.0))
    sky((0.72, 0.84, 1.0), 0.75, ((-0.5, -0.9, 0.9), 1.6, 25, (1, 0.96, 0.9))); camera((0.05, -4.2, 1.15), (0.03, 0, 0.69), 19.8, 4.15, 3.2); return (0.218, 0.258), 1.0


SCENES = {1: cushion, 2: lambda: hike_view(hike()), 3: lawn}


def render(k, draft):
    reset(); size, ev = SCENES[k](); use_gpu(); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "GPU"; big = 3 if draft else 4; w, h = round(size[0] * PPM), round(size[1] * PPM); s.render.resolution_x, s.render.resolution_y = w * big, h * big; s.cycles.samples = 64 if draft else 768; s.cycles.use_denoising = True; s.cycles.denoiser = "OPENIMAGEDENOISE"; s.cycles.max_bounces = 8; s.cycles.transparent_max_bounces = max(48, s.cycles.transparent_max_bounces)
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = ev; s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_depth = "8"; s.render.use_stamp = False
    out = pathlib.Path(draft) if draft else ROOT / "build/art-family"; out.mkdir(parents=True, exist_ok=True); s.render.filepath = str(out / f"frame-{k}.png"); bpy.ops.render.render(write_still=True)
    if draft: return
    im = bpy.data.images.load(s.render.filepath); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a = a.reshape(h * big, w * big, 4)[..., :3]; a = np.where(a < 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).reshape(h, big, w, big, 3).mean((1, 3)); a = np.where(a < 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055); a = np.clip(a, 0.015, 0.925)
    j = bpy.data.images.new("small", w, h); j.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1))], -1).astype(np.float32).ravel()); folder = ROOT / f"materials/art-foyer-frame-{k}"; j.filepath_raw = str(folder / "color.jpg"); j.file_format = "JPEG"; j.save(quality=93)
    m = {"id": f"art-foyer-frame-{k}", "color": "#ffffff", "roughness": 0.5, "metallic": 0, "size_m": list(size), "texels_per_m": PPM, "files": {"color": "color.jpg"}, "source": "made for this project: the characters of the game (assets/people/) in a scene of their own, rendered by assets/art-kit/family.py", "license": "Original work"}; (folder / "material.json").write_text(json.dumps(m, indent=2) + "\n")


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; draft = args[args.index("--draft") + 1] if "--draft" in args else None; lock = open(ROOT / "build/gpu.lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX)      # one render or bake at a time
for k in [int(a) for a in args if a in "123"] or [1, 2, 3]: render(k, draft); print("frame", k, "done")
