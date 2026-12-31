"""Loads grown plants (pipeline/grow.py) into Blender, so bakes and reference pictures include them."""
import json, math, pathlib
import bpy, numpy as np
from bl.common import ROOT, material

FOLDER = ROOT / "build/plants"


def leaf_material():
    m = bpy.data.materials.get("plant-leaf")
    if m:
        return m
    m = bpy.data.materials.new("plant-leaf"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, link = nt.nodes.new, nt.links.new
    col, thick = N("ShaderNodeAttribute"), N("ShaderNodeAttribute"); col.attribute_name = "tint"; thick.attribute_name = "thick"
    p, t, mix, out = N("ShaderNodeBsdfPrincipled"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial")
    p.inputs["Roughness"].default_value = 0.5; p.inputs["Specular IOR Level"].default_value = 0.4
    glow = N("ShaderNodeVectorMath"); glow.operation = "MULTIPLY"; glow.inputs[1].default_value = (1.35, 1.25, 0.55)
    f = N("ShaderNodeMapRange"); f.inputs["To Min"].default_value, f.inputs["To Max"].default_value = 0.42, 0.0
    link(col.outputs["Color"], p.inputs["Base Color"]); link(col.outputs["Vector"], glow.inputs[0]); link(glow.outputs[0], t.inputs["Color"])
    link(thick.outputs["Fac"], f.inputs["Value"]); link(f.outputs[0], mix.inputs[0]); link(p.outputs[0], mix.inputs[1]); link(t.outputs[0], mix.inputs[2]); link(mix.outputs[0], out.inputs[0])
    return m


def painted_material(name, under=None, gloss=1.0):
    """Leaves and needles from a picture with an outline. The vertex color tints it. See pipeline/grow_trees.py."""
    m = bpy.data.materials.new(f"plant-leaf-{name}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, link = nt.nodes.new, nt.links.new; src = FOLDER / name
    def math_(op, a, b): n = N("ShaderNodeMath"); n.operation = op; [link(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate((a, b))]; return n.outputs[0]
    def vec(op, a, b): n = N("ShaderNodeVectorMath"); n.operation = op; [link(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate((a, b))]; return n.outputs[0]
    def mix(f, a, b): n = N("ShaderNodeMix"); n.data_type = "RGBA"; s = {i.identifier: i for i in n.inputs}; [link(v, s[k]) if hasattr(v, "links") else setattr(s[k], "default_value", v) for k, v in (("Factor_Float", f), ("A_Color", a), ("B_Color", b))]; return next(o for o in n.outputs if o.type == "RGBA")
    tint, thick = N("ShaderNodeAttribute"), N("ShaderNodeAttribute"); tint.attribute_name = "tint"; thick.attribute_name = "thick"; uv, xyz, geo = N("ShaderNodeUVMap"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeNewGeometry"); uv.uv_map = "UVMap"; link(uv.outputs[0], xyz.inputs[0]); has = math_("GREATER_THAN", xyz.outputs[0], -0.001)
    pic = N("ShaderNodeTexImage"); pic.image = bpy.data.images.load(str(src / "leaves.png"), check_existing=True); pic.image.alpha_mode = "CHANNEL_PACKED"; color = vec("MULTIPLY", mix(has, (1, 1, 1, 1), pic.outputs[0]), tint.outputs["Vector"]); alpha = math_("MAXIMUM", math_("SUBTRACT", 1.0, has), pic.outputs[1])
    if under: color = vec("MULTIPLY", color, mix(geo.outputs["Backfacing"], (1, 1, 1, 1), (*under, 1)))
    p, t, both, hole, cut, out = N("ShaderNodeBsdfPrincipled"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial")
    p.inputs["Roughness"].default_value = 0.5; p.inputs["Specular IOR Level"].default_value = 0.4 * min(gloss, 1.6)
    if (src / "leaves-shape.png").exists():
        q = N("ShaderNodeTexImage"); q.image = bpy.data.images.load(str(src / "leaves-shape.png"), check_existing=True); q.image.colorspace_settings.name = "Non-Color"; sep, up, nm = N("ShaderNodeSeparateColor"), N("ShaderNodeCombineColor"), N("ShaderNodeNormalMap"); link(q.outputs[0], sep.inputs[0]); x, y = sep.outputs[0], sep.outputs[1]
        sq = lambda v: math_("POWER", math_("ABSOLUTE", math_("SUBTRACT", math_("MULTIPLY", v, 2.0), 1.0), 0.0), 2.0); z = math_("POWER", math_("MAXIMUM", math_("SUBTRACT", 1.0, math_("ADD", sq(x), sq(y))), 0.04), 0.5); link(x, up.inputs[0]); link(y, up.inputs[1]); link(math_("ADD", math_("MULTIPLY", z, 0.5), 0.5), up.inputs[2]); link(up.outputs[0], nm.inputs["Color"]); nm.uv_map = "UVMap"
        link(nm.outputs[0], p.inputs["Normal"]); color = vec("SCALE", color, (0, 0, 0)); n = color.node; link(mix(has, (1, 1, 1, 1), sep.outputs[2]), n.inputs["Scale"])
    glow = vec("MULTIPLY", color, (1.35, 1.25, 0.55)); f = N("ShaderNodeMapRange"); f.inputs["To Min"].default_value, f.inputs["To Max"].default_value = 0.42, 0.0; link(color, p.inputs["Base Color"]); link(glow, t.inputs["Color"]); link(thick.outputs["Fac"], f.inputs["Value"])
    link(f.outputs[0], both.inputs[0]); link(p.outputs[0], both.inputs[1]); link(t.outputs[0], both.inputs[2]); link(alpha, cut.inputs[0]); link(hole.outputs[0], cut.inputs[1]); link(both.outputs[0], cut.inputs[2]); link(cut.outputs[0], out.inputs[0]); return m


def read(pid):
    info = json.loads((FOLDER / pid / "plant.json").read_text()); f = FOLDER / pid / "pressed.bin"; blob = (f if f.exists() else FOLDER / pid / "plant.bin").read_bytes()      # pressed: see against_walls.py
    def get(k):
        a = info["arrays"][k]; v = np.frombuffer(blob, a["type"], a["count"] * a["size"], a["at"]); v = v * np.float32(a["scale"]) if "scale" in a else v; return v.reshape(a["count"], a["size"]) if a["size"] > 1 else v
    return info, get


def mesh(name, p, tris, normals, attrs, uv=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(p)); me.vertices.foreach_set("co", p.astype(np.float32).ravel())
    me.loops.add(tris.size); me.loops.foreach_set("vertex_index", tris.ravel().astype(np.int32)); me.polygons.add(len(tris))
    me.polygons.foreach_set("loop_start", np.arange(0, tris.size, 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(tris), bool))
    if uv is not None:
        me.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv[tris.ravel()].astype(np.float32).ravel())
    for k, (kind, v) in attrs.items():
        me.attributes.new(k, kind, "POINT").data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", v.astype(np.float32).ravel())
    me.update(calc_edges=True); me.normals_split_custom_set_from_vertices(normals.tolist())
    return me


def load(pid, lod=0, share=1.0):
    """Meshes for one plant: leaves and flowers in one, wood in another. lod and share show a simpler version, as the browser does far away."""
    tag = pid if lod == 0 and share == 1 else f"{pid}-lod{lod}-{share:.2f}"
    if f"{tag}-leaves" in bpy.data.meshes:
        return [bpy.data.meshes[n] for n in (f"{tag}-leaves", f"{tag}-wood") if n in bpy.data.meshes]
    info, get = read(pid); P, NN, C, T, U, I, o = [], [], [], [], [], [], 0; fill = share ** -info.get("fill", 0.45)
    for b in info["batches"]:
        few = max(1, round(b["count"] * share)); g = lambda k: get(f"{b['name']}.lod{min(lod, len(b['lods']) - 1)}.{k}"); whole = get; get_ = lambda k: whole(k)[:few]; q = get_(f"{b['name']}.turn"); x, y, z, w = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
        R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)
        v, n, s = g("position"), g("normal"), get_(f"{b['name']}.look")[:, 0] * fill; k, c = len(v), len(R)
        P.append((np.einsum("iab,vb->iva", R, v) * s[:, None, None] + get_(f"{b['name']}.offset")[:, None]).reshape(-1, 3)); NN.append(np.einsum("iab,vb->iva", R, n).reshape(-1, 3))
        C.append(np.tile(g("color"), (c, 1))); T.append(np.tile(g("sway")[:, 3], c)); U.append(np.tile(g("uv"), (c, 1))); I.append((g("index").reshape(-1, 3).astype(np.int64)[None] + (np.arange(c) * k)[:, None, None]).reshape(-1, 3) + o); o += k * c
    f = np.concatenate
    painted = info.get("leafmap"); me = mesh(f"{tag}-leaves", f(P), f(I), f(NN), {"tint": ("FLOAT_VECTOR", f(C)), "thick": ("FLOAT", f(T))}, f(U) if painted else None); out = [me]
    if painted:
        key = f"{painted}|{info.get('under')}|{info.get('gloss', 1)}"; found = next((m for m in bpy.data.materials if m.get("plant_key") == key), None)
        if not found: found = painted_material(painted, info.get("under"), info.get("gloss", 1.0)); found["plant_key"] = key
        me.materials.append(found); c = bpy.context.scene.cycles; c.transparent_max_bounces = max(c.transparent_max_bounces, 64)      # light passes the holes of many pictures on its way through a crown
    else: me.materials.append(leaf_material())
    if "wood" in info:
        n = f"wood.lod{lod}" if lod and f"wood.lod{lod}.index" in info["arrays"] else "wood"; me = mesh(f"{tag}-wood", get(f"{n}.position"), get(f"{n}.index").reshape(-1, 3), get(f"{n}.normal"), {}, get(f"{n}.uv")); me.materials.append(material(info["wood"]["material"])); out.append(me)
    return out


def place(plants):
    for i, p in enumerate(plants):
        for me in load(p["plant"]):
            o = bpy.data.objects.new(f"plant-{i}-{me.name}", me); bpy.context.scene.collection.objects.link(o); o["role"] = "plant"
            o.location = p["position"]; o.rotation_euler = (0, 0, math.radians(p.get("rotation", 0))); o.scale = [p.get("scale", 1)] * 3


def cards(cfg, toward):
    """The far woods for bakes and reference pictures: the same flat cards as in the browser, all turned to one point."""
    src = FOLDER / cfg["set"]; info = json.loads((src / "cards.json").read_text()); w, h, sink = info["width"], info["height"], info["sink"]; mats = []
    for k in range(len(info["cards"])):
        m = bpy.data.materials.new(f"card-{k}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, link = nt.nodes.new, nt.links.new
        t = N("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(src / f"color-{k}.png"), check_existing=True); p, b, mix, hole, cut, out = N("ShaderNodeBsdfDiffuse"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial"); mix.inputs[0].default_value = 0.35
        for s in (p, b): link(t.outputs[0], s.inputs[0])
        link(p.outputs[0], mix.inputs[1]); link(b.outputs[0], mix.inputs[2]); link(t.outputs[1], cut.inputs[0]); link(hole.outputs[0], cut.inputs[1]); link(mix.outputs[0], cut.inputs[2]); link(cut.outputs[0], out.inputs[0]); mats.append(m)
    V, F, M, UV = [], [], [], []
    for x, y, z, size, k, tone in cfg["trees"]:
        d = np.array([x - toward[0], y - toward[1]]); d /= np.linalg.norm(d); r = np.array([d[1], -d[0]]); o = len(V)
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): q = r * (u - 0.5) * w * size; V.append((x + q[0], y + q[1], z + (v * h - sink) * size)); UV.append((u, v))
        F.append((o, o + 1, o + 2, o + 3)); M.append(int(k))
    me = bpy.data.meshes.new("woods"); me.from_pydata(V, [], F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set("material_index", M); me.uv_layers.new(name="UVMap").uv.foreach_set("vector", [c for uv in UV for c in uv])
    o = bpy.data.objects.new("plant-woods", me); bpy.context.scene.collection.objects.link(o); o["role"] = "plant"


def lawn_map(out, area, step=0.0625, surface="ground-lawn", headroom=1.9):
    """Height of the lawn and where it is open, so live grass knows where to grow. It grows under roof
    overhangs and trees, but not under paving, beds, decks, or the house."""
    from mathutils import Vector
    x0, y0, x1, y1 = area; nx, ny = round((x1 - x0) / step), round((y1 - y0) / step); grid = np.zeros((ny, nx, 2), np.float32)
    s = bpy.context.scene; bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get(); down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    lawns = [(o, o.evaluated_get(deps), o.matrix_world.inverted(), [i for i, m in enumerate(o.data.materials) if m and m.name == surface]) for o in bpy.data.objects if o.type == "MESH"]
    lawns = [l for l in lawns if l[3]]
    for j in range(ny):
        for i in range(nx):
            x, y, z = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step, None
            for o, e, inv, slots in lawns:
                hit, p, _, face = e.ray_cast(inv @ Vector((x, y, 30)), inv.to_3x3() @ down)
                if hit and e.data.polygons[face].material_index in slots: h = (o.matrix_world @ p).z; z = h if z is None else max(z, h)
            if z is None: continue
            hit, p, n, *_ = s.ray_cast(deps, Vector((x, y, z + 0.002)), up)      # leaving through a top face means it started inside something solid
            grid[j, i] = z, not (hit and (p.z - z < headroom or n.z > 0.5))
    grid.tofile(out / "lawn.f32"); (out / "lawn.json").write_text(json.dumps({"area": area, "size": [nx, ny]}))
