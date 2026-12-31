"""Photographs grown trees for the far woods: one picture each for color, shape, and shade. The browser and the bakes show them on flat cards.

    pipeline/run.sh cards woods      reads plants/cards-woods.json, writes build/plants/cards-woods/

"trees" lists plants, one per picture, or groups: [[plant, x, y, turn, size], ...]. All views of "turns" are taken of each.
"""
import json, math, pathlib, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import ROOT, reset, use_gpu
from bl.plants import load, read

name = "cards-" + sys.argv[sys.argv.index("--") + 1]; spec = json.loads((ROOT / f"plants/{name}.json").read_text()); OUT = ROOT / "build/plants" / name; OUT.mkdir(parents=True, exist_ok=True)
W, H, DENSITY = spec["width"], spec["height"], spec["texels_per_m"]; px, py = round(W * DENSITY), round(H * DENSITY)
if px % 32 or py % 32: raise SystemExit(f"{name}: pictures of {px} x {py} cannot be halved five times. Choose width, height, and texels_per_m so that both are a multiple of 32")
reset(); use_gpu(); scene = bpy.context.scene; scene.render.film_transparent = True; scene.cycles.samples = 48; scene.cycles.use_denoising = False; scene.cycles.max_bounces = 0; scene.cycles.filter_width = 1.0; scene.cycles.transparent_max_bounces = 1
scene.render.resolution_x, scene.render.resolution_y = px, py; scene.view_settings.view_transform = "Raw"; scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGBA"; scene.render.image_settings.color_depth = "8"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = max(W, H); cam.data.clip_end = 200; cam.matrix_world = Matrix.Translation((0, -60, H / 2 - 0.15)) @ Matrix.Rotation(math.pi / 2, 4, "X")
if W > H: cam.data.sensor_fit = "HORIZONTAL"
cards = []


def only(m, what, crown):
    """Makes a material glow with one property. Painted leaves keep their outline."""
    nt = m.node_tree; N, link = nt.nodes.new, nt.links.new; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); e = N("ShaderNodeEmission"); cut = out.inputs[0].links[0].from_node if out.inputs[0].links else None
    if cut and cut.type == "MIX_SHADER" and cut.inputs[1].links and cut.inputs[1].links[0].from_node.type == "BSDF_TRANSPARENT": link(e.outputs[0], cut.inputs[2])
    else: link(e.outputs[0], out.inputs[0])
    geo = N("ShaderNodeNewGeometry")
    if what == "color":
        p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); s = p.inputs["Base Color"]
        g = N("ShaderNodeGamma"); g.inputs[1].default_value = 1 / 2.2                                     # stored the way screens expect it
        if s.links: link(s.links[0].from_socket, g.inputs[0])
        else: g.inputs[0].default_value = s.default_value
        link(g.outputs[0], e.inputs[0])
    elif what == "shape":                                       # half the leaf's own direction, half the crown's, so a far tree still has a sunny side
        (cx, cz, r, h) = crown; sub, mul, add, half, nrm = (N("ShaderNodeVectorMath") for _ in range(5)); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (cx, 0, cz); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = (1 / r, 1 / r, 1 / h); add.operation = "ADD"; nrm.operation = "NORMALIZE"
        link(geo.outputs["Position"], sub.inputs[0]); link(sub.outputs[0], mul.inputs[0]); link(mul.outputs[0], add.inputs[0]); link(geo.outputs["Normal"], add.inputs[1]); link(add.outputs[0], nrm.inputs[0]); half.operation = "MULTIPLY_ADD"; half.inputs[1].default_value = (0.5, -0.5, 0.5); half.inputs[2].default_value = (0.5, 0.5, 0.5); link(nrm.outputs[0], half.inputs[0]); link(half.outputs[0], e.inputs[0])
    else: ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 1; ao.inputs["Distance"].default_value = 2.2; link(ao.outputs["AO"], e.inputs[0])


def shot(path):
    scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)


for t in spec["trees"]:
    group = [[t, 0, 0, 0, 1]] if isinstance(t, str) else t; obs, tops, bases, wide = [], [], [], []
    for plant, x, y, turn, size in group:
        info, _ = read(plant); own = json.loads((ROOT / f"plants/{plant}.json").read_text()).get("crown", {}); base = own.get("base", info["height"] * (0.45 if info["height"] > 8 else 0)); tops.append(info["height"] * size); bases.append(base * size); wide.append(math.hypot(x, y) + own.get("radius", info["radius"]) * size)
        for me in load(plant): o = bpy.data.objects.new(me.name, me); scene.collection.objects.link(o); obs.append((o, x, y, turn, size))
    crown = json.loads((ROOT / f"plants/{t}.json").read_text()).get("crown") if isinstance(t, str) else None; crown = crown or dict(base=min(bases), top=max(tops), radius=max(wide)); mid = (crown["base"] + crown["top"]) / 2; scene.cycles.transparent_max_bounces = 64 if any(read(g[0])[0].get("leafmap") for g in group) else 1
    for turn in spec["turns"]:
        for o, x, y, own, size in obs: a = math.radians(turn); o.location = (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), 0); o.rotation_euler.z = a + math.radians(own); o.scale = [size] * 3
        k = len(cards); cards.append(dict(tree=t if isinstance(t, str) else "group", turn=turn, top=round(max(tops), 2), base=crown["base"], radius=crown["radius"]))
        for what in ("color", "shape", "shade"):
            keep, made = {}, {}
            for o, *_ in obs:
                m = o.data.materials[0]; keep[o.data.name] = keep.get(o.data.name, m)
                if m.name not in made and m not in made.values(): made[m.name] = m.copy(); only(made[m.name], what, (0, mid, crown["radius"], (crown["top"] - crown["base"]) / 2))
                if m not in made.values(): o.data.materials[0] = made[m.name]
            shot(OUT / f"{what}-{k}.png")
            for o, *_ in obs: o.data.materials[0] = keep[o.data.name]
    for o, *_ in obs: bpy.data.objects.remove(o)
(OUT / "cards.json").write_text(json.dumps(dict(width=W, height=H, sink=0.15, pixels=[px, py], cards=cards)))
