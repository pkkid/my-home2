"""Shared Blender helpers: scene setup, materials, modeling, lightmap UVs, export.

Units are meters, Z up. Every object carries custom properties that the exporter passes on:
  role   shell (fixed, lightmapped) | dynamic (lit by probes) | glass | mirror | light
  atlas  name of the lightmap the object belongs to, for role=shell
"""
import json, math, os, pathlib, re, subprocess, sys, tempfile
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "assets/kit"))      # the helpers that more than one asset uses


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    return s


def use_gpu():
    """Turns on OptiX and fails loudly if it is missing, so nothing bakes on the CPU by accident."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    found = [d for d in prefs.devices if d.type == "OPTIX"]
    if not found:
        raise SystemExit("No OptiX device. Use the Blender in .tools/, not /usr/bin/blender.")
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "GPU"
    s.render.use_persistent_data = True
    return found[0].name


# ---------------------------------------------------------------- materials

def srgb(hexcode):
    c = [int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def material_spec(mid):
    """Wall paint needs no folder: `paint-c6c2ba` is that color in the finish of materials/paint-wall-gray."""
    f = ROOT / "materials" / mid / "material.json"
    if not f.exists() and re.fullmatch("paint-[0-9a-f]{6}", mid): return {**material_spec("paint-wall-gray"), "id": mid, "color": "#" + mid[6:]}
    return json.loads(f.read_text())


def material(mid):
    """Builds the Cycles version of materials/<mid>. The browser builds its own from the same file."""
    if mid in bpy.data.materials:
        return bpy.data.materials[mid]
    spec, folder = material_spec(mid), ROOT / "materials" / mid
    m = bpy.data.materials.new(mid)
    m.use_nodes = True
    nt = m.node_tree
    nodes, link = nt.nodes, nt.links.new
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    kind = spec.get("kind", "standard")
    color = srgb(spec.get("color", "#ffffff"))

    if kind == "glass":
        # Clear for shadow and bounce rays, so windows let light in without noise.
        path, mix = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader")
        clear, glossy = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeBsdfGlossy")
        fres = nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.5
        glossy.inputs["Roughness"].default_value = 0.0
        mul = nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        both = nodes.new("ShaderNodeMath"); both.operation = "MULTIPLY"; both.inputs[1].default_value = 1.9; both.use_clamp = True     # a pane reflects twice
        link(fres.outputs[0], both.inputs[0]); link(both.outputs[0], mul.inputs[0]); link(path.outputs["Is Camera Ray"], mul.inputs[1])
        through = clear.outputs[0]
        if "milky" in spec:                                    # stained or hazy glass: light takes on its color, and part of it is scattered
            haze, both2 = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader"); both2.inputs[0].default_value = spec["milky"]
            if "color" in spec.get("files", {}):
                n = nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(folder / spec["files"]["color"]), check_existing=True)
                for q in (haze, clear): link(n.outputs[0], q.inputs["Color"])
            else:
                for q in (haze, clear): q.inputs["Color"].default_value = (*color, 1)
            link(clear.outputs[0], both2.inputs[1]); link(haze.outputs[0], both2.inputs[2]); through = both2.outputs[0]
        link(mul.outputs[0], mix.inputs[0]); link(through, mix.inputs[1]); link(glossy.outputs[0], mix.inputs[2])
        link(mix.outputs[0], out.inputs[0])
        return m
    if kind == "emissive":
        e, d, both = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeBsdfPrincipled"), nodes.new("ShaderNodeAddShader")
        d.inputs["Base Color"].default_value = (*color, 1); d.inputs["Roughness"].default_value = spec.get("roughness", 0.3)
        e.inputs["Strength"].default_value = 0; e.name = "EMIT"
        link(d.outputs[0], both.inputs[0]); link(e.outputs[0], both.inputs[1]); link(both.outputs[0], out.inputs[0])
        return m

    p = nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = spec.get("roughness", 0.5)
    p.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    if spec.get("sheen"):          # velvet and other fuzzy cloth: brighter where it turns away
        p.inputs["Sheen Weight"].default_value = spec["sheen"]; p.inputs["Sheen Roughness"].default_value = spec.get("sheen_roughness", 0.4)
        p.inputs["Sheen Tint"].default_value = (*srgb(spec.get("sheen_color", "#ffffff")), 1)
    files = spec.get("files", {})

    def tex(key, data):
        n = nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(folder / files[key]), check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n

    if "color" in files:
        mul = nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1
        a, b = [i for i in mul.inputs if i.type == "RGBA"]
        link(tex("color", False).outputs[0], a); b.default_value = (*color, 1)
        link([o for o in mul.outputs if o.type == "RGBA"][0], p.inputs["Base Color"])
    if "roughness" in files:
        lo, hi = spec.get("roughness_range", [0, 1])
        r = nodes.new("ShaderNodeMapRange")
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = lo, hi
        link(tex("roughness", True).outputs[0], r.inputs["Value"]); link(r.outputs[0], p.inputs["Roughness"])
    if "normal" in files:
        n = nodes.new("ShaderNodeNormalMap")
        n.inputs["Strength"].default_value = spec.get("normal_strength", 1.0)
        link(tex("normal", True).outputs[0], n.inputs["Color"]); link(n.outputs[0], p.inputs["Normal"])
    surface = p.outputs[0]
    if spec.get("translucency"):
        t, mix = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeMixShader")
        t.inputs["Color"].default_value = (*color, 1)
        for l in p.inputs["Base Color"].links: link(l.from_socket, t.inputs["Color"])      # light takes on the color of the cloth on its way through
        mix.inputs[0].default_value = spec["translucency"]
        if spec.get("through"):                                       # and on a color of its own, like linen in the sun
            by = nodes.new("ShaderNodeMix"); by.data_type = "RGBA"; by.blend_type = "MULTIPLY"; by.inputs["Factor"].default_value = 1; a, b = [i for i in by.inputs if i.type == "RGBA"]; a.default_value = t.inputs["Color"].default_value; b.default_value = (*srgb(spec["through"]), 1)
            for l in t.inputs["Color"].links: link(l.from_socket, a)
            link([o for o in by.outputs if o.type == "RGBA"][0], t.inputs["Color"])
        link(surface, mix.inputs[1]); link(t.outputs[0], mix.inputs[2]); surface = mix.outputs[0]
    if spec.get("sheet"):             # a cloth that is modeled with two sides is still one cloth, so light passes through its color once and not twice
        g, clear, mix = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeMixShader"); link(g.outputs["Backfacing"], mix.inputs[0]); link(surface, mix.inputs[1]); link(clear.outputs[0], mix.inputs[2]); surface = mix.outputs[0]
    link(surface, out.inputs[0])
    return m


# ---------------------------------------------------------------- modeling

def add(name, mesh, mat=None, role="shell", atlas=None, parent=None):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        for mid in ([mat] if isinstance(mat, str) else mat):
            mesh.materials.append(material(mid))
    o["role"] = role
    if atlas:
        o["atlas"] = atlas
    if parent:
        o.parent = parent
    return o


def inside_out(o):
    """The closed shapes of a mesh that look inward. The volume inside a closed shape, counted with the direction of its faces, is then negative.
    Returns [(triangles, middle, area)], triangles as numbers of me.loop_triangles."""
    import numpy as np
    me = o.data; me.calc_loop_triangles(); tri = np.arange(len(me.loop_triangles)); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3);
    _, same = np.unique(np.round(P, 5), axis=0, return_inverse=True); T = same.ravel()[T]; n = same.max() + 1; Q = np.zeros((n, 3)); Q[same.ravel()] = P      # points in the same spot count as one
    good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, tri = T[good], tri[good]
    if not len(T): return []
    part = np.arange(n)                                        # shapes that hang together
    while True:
        low = part[T].min(1); new = part.copy(); [np.minimum.at(new, T[:, k], low) for k in range(3)]; new = new[new]
        if (new == part).all(): break
        part = new
    of = part[T[:, 0]]; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); own = np.tile(of, 3); one = E[:, 0] < E[:, 1]; key = np.sort(E, 1) @ [n, 1]
    ids, inv = np.unique(key, return_inverse=True); open_ = np.bincount(inv.ravel()) == 1; loose = np.bincount(own, open_[inv.ravel()], minlength=n)      # edges with one face only
    mid = np.zeros((n, 3)); num = np.maximum(np.bincount(of, minlength=n), 1)
    for k in range(3): mid[:, k] = np.bincount(of, Q[T].mean(1)[:, k], minlength=n) / num
    A, B, C = (Q[T[:, k]] - mid[of] for k in range(3)); vol = np.bincount(of, np.einsum("ij,ij->i", A, np.cross(B, C)) / 6, minlength=n); area = np.bincount(of, np.linalg.norm(np.cross(B - A, C - A), axis=1) / 2, minlength=n); edge = np.bincount(own, minlength=n)
    return [(tri[of == c], mid[c], float(area[c])) for c in np.flatnonzero((area > 0) & (loose == 0)) if vol[c] < -1e-10 and vol[c] / area[c] ** 1.5 < -1e-5]


def outward(o):
    """Turns closed shapes that were built inside out. Browsers hide surfaces seen from behind, and their baked light is black."""
    found = inside_out(o)
    if not found: return 0
    me = o.data; turn = {me.loop_triangles[int(t)].polygon_index for q, *_ in found for t in q}; own = me.has_custom_normals
    want = [{me.loops[l].vertex_index: me.corner_normals[l].vector.copy() for l in p.loop_indices} for p in me.polygons] if own else None
    for i in turn: me.polygons[i].flip()
    me.update()
    if own: me.normals_split_custom_set([(-want[p.index][me.loops[l].vertex_index] if p.index in turn else want[p.index][me.loops[l].vertex_index]) for p in me.polygons for l in p.loop_indices])
    return len(found)


def box(name, lo, hi, mat, bevel=0.003, **kw):
    lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi))      # corners in either order: a box must never come out inside out
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    size, mid = hi - lo, (hi + lo) / 2
    for v in bm.verts:
        v.co = Vector([v.co[i] * size[i] + mid[i] for i in range(3)])
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.45), segments=2,
                        profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, mat, **kw)
    harden(o, 50) if bevel else smooth(o)
    return o


def lathe(name, profile, mat, segments=48, **kw):
    """Spins a list of (radius, z) points around Z."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in
                      (i * 2 * math.pi / segments for i in range(segments))] if r > 1e-6 else [bm.verts.new((0, 0, z))])
    for a, b in zip(rings, rings[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            quad = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            quad = list(dict.fromkeys(quad))
            if len(quad) > 2:
                bm.faces.new(quad)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, mat, **kw)
    smooth(o)
    return o


def smooth(o, angle=35):
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.data.set_sharp_from_angle(angle=math.radians(angle))


def harden(o, angle=35):
    """Smooth shading that keeps large flat faces truly flat: rounding stays inside the bevels next to them.
    Plain smooth shading bends the light across the whole face and makes a door or a board look curved."""
    smooth(o, angle)
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); normals = [None] * len(me.loops)
    for v in bm.verts:
        left = set(v.link_faces)
        while left:                                    # faces around this corner, up to the next sharp edge
            fan, todo = [], [left.pop()]
            while todo:
                f = todo.pop(); fan.append(f)
                for e in f.edges:
                    if v in e.verts and e.smooth:
                        for g in e.link_faces:
                            if g in left: left.remove(g); todo.append(g)
            groups = []
            for f in fan:
                for g in groups:
                    if g[0].dot(f.normal) > 0.99995: g[1] += f.calc_area(); break
                else: groups.append([f.normal.copy(), f.calc_area()])
            groups.sort(key=lambda g: -g[1])
            n = groups[0][0] if len(groups) == 1 or groups[0][1] > 3 * groups[1][1] else sum((g[0] * g[1] for g in groups), Vector()).normalized()
            for f in fan:
                for l in f.loops:
                    if l.vert == v: normals[l.index] = n
    bm.free(); me.normals_split_custom_set(normals)


def tube(name, points, radii, mat, segments=16, **kw):
    """A round bar along a smooth line through points, with rounded ends."""
    pts, rs = [], []
    for k in range(len(points) - 1):
        a, b, c, d = points[max(k - 1, 0)], points[k], points[k + 1], points[min(k + 2, len(points) - 1)]
        for i in range(6):
            t = i / 6; pts.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)); rs.append(radii[k] + (radii[k + 1] - radii[k]) * t)
    pts.append(points[-1]); rs.append(radii[-1])
    first, last = (pts[1] - pts[0]).normalized(), (pts[-1] - pts[-2]).normalized()
    caps = [(math.sin(a), math.cos(a)) for a in (math.radians(d) for d in (88, 60, 30))]
    rings = [(pts[0] - first * rs[0] * s, rs[0] * c) for s, c in caps] + list(zip(pts, rs)) + [(pts[-1] + last * rs[-1] * s, rs[-1] * c) for s, c in reversed(caps)]
    bm = bmesh.new(); up = Vector((0, 0, 1)) if abs(first.z) < 0.9 else Vector((1, 0, 0)); loops = []
    for k, (p, r) in enumerate(rings):
        d = (rings[min(k + 1, len(rings) - 1)][0] - rings[max(k - 1, 0)][0]).normalized(); x = d.cross(up).normalized(); y = x.cross(d)
        loops.append([bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in (i * 2 * math.pi / segments for i in range(segments))])
    for a, b in zip(loops, loops[1:]):
        for i in range(segments): bm.faces.new((a[i], a[i - 1], b[i - 1], b[i]))
    bm.faces.new(loops[0]); bm.faces.new(loops[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = add(name, me, mat, **kw); smooth(o, 60); return o


def cut(o, lo, hi):
    """Cuts a clean box-shaped opening through o."""
    c = box("cutter", lo, hi, None, bevel=0)
    mod = o.modifiers.new("cut", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.solver = "EXACT"; mod.object = c
    apply(o)
    bpy.data.objects.remove(c)
    for i in reversed([i for i, m in enumerate(o.data.materials) if m is None]):
        o.data.materials.pop(index=i)


def apply(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me


def join(name, objs):
    if len(objs) == 1: objs[0].name = name; return objs[0]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def move(o, loc=(0, 0, 0), rot_z=0):
    o.location, o.rotation_euler = loc, (0, 0, math.radians(rot_z))
    return o


def world_uv(o, along=None):
    """Box-projects uv0 in real meters, scaled by the material's real texture size."""
    me = o.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    sizes = [material_spec(m.name).get("size_m", [1, 1]) if m else [1, 1] for m in me.materials] or [[1, 1]]
    turn = [material_spec(m.name).get("turn", False) if m else False for m in me.materials] or [False]
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        su, sv = sizes[min(poly.material_index, len(sizes) - 1)]
        for li in poly.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            u, v = {0: (c.y * (1 if n.x > 0 else -1), c.z), 1: (c.x * (-1 if n.y > 0 else 1), c.z), 2: (c.x, c.y)}[ax]
            if along == "x" or (along is None and turn[min(poly.material_index, len(turn) - 1)]):
                u, v = v, u
            uv.data[li].uv = (u / su, v / sv)


# ---------------------------------------------------------------- lightmap UVs

def unroll(me, points):
    """Notes where each vertex of a molding would be if its profile were pressed flat. None: leave it where it is."""
    f = me.attributes.new("unrolled", "BOOLEAN", "POINT"); u = me.attributes.new("unroll", "FLOAT_VECTOR", "POINT")
    f.data.foreach_set("value", [p is not None for p in points]); u.data.foreach_set("vector", [c for p in points for c in (p or (0, 0, 0))])


def run_length(profile):
    """How far along the profile each of its points lies."""
    d = [0.0]
    for (a, b), (c, e) in zip(profile, profile[1:]): d.append(d[-1] + math.hypot(c - a, e - b))
    return d


def pack_atlas(name, size):
    """Lays every object in one light map out flat in uv1, at an even number of texels per meter. See pipeline/unwrap.py."""
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.get("atlas") == name]; data = {}
    for k, o in enumerate(objs):
        t = o.modifiers.new("t", "TRIANGULATE"); t.keep_custom_normals = True; apply(o); me = o.data
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); m = np.array(o.matrix_world); v = v.reshape(-1, 3)
        if "unrolled" in me.attributes:                                # moldings are laid out as one flat strip, because their curves are finer than a texel
            f = np.empty(len(v), bool); u = np.empty(len(v) * 3, np.float32); me.attributes["unrolled"].data.foreach_get("value", f); me.attributes["unroll"].data.foreach_get("vector", u); v = np.where(f[:, None], u.reshape(-1, 3), v)
        data[f"v{k}"] = (v @ m[:3, :3].T + m[:3, 3]).astype(np.float32)
        t = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", t); data[f"t{k}"] = t.reshape(-1, 3).astype(np.uint32)
    with tempfile.TemporaryDirectory() as tmp:
        np.savez(f"{tmp}/in.npz", **data); env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        subprocess.run([str(ROOT / "pipeline/unwrap.py"), f"{tmp}/in.npz", str(size), f"{tmp}/out.npz"], check=True, env=env); r = np.load(f"{tmp}/out.npz"); r = {k: r[k] for k in r.files}
    for k, o in enumerate(objs):
        me = o.data; lm = me.uv_layers.get("Lightmap") or me.uv_layers.new(name="Lightmap"); lm.data.foreach_set("uv", r[f"uv{k}"].ravel()); me.uv_layers.active = me.uv_layers[0]; me.update()
    print(f"atlas {name}: {len(objs)} objects, {r['texels']:.0f} texels per meter")
    return float(r["texels"])


# ---------------------------------------------------------------- export

def export_glb(path, objs):
    for o in bpy.context.view_layer.objects:
        o.select_set(o in objs)
    bpy.ops.export_scene.gltf(
        filepath=str(path), export_format="GLB", use_selection=True, export_apply=True,
        export_image_format="NONE", export_extras=True, export_yup=True, export_attributes=True,
        export_tangents=False, export_lights=False, export_cameras=False, export_animations=False)


def write_index(out, cfg):
    """Lists the materials used and how bright each lamp's surface is at full power."""
    (out / "materials.json").write_text(json.dumps(sorted({m.name for o in bpy.data.objects if o.type == "MESH" and o.get("role") != "plant" for m in o.data.materials if m})))
    lamps = {}
    for name, spec in cfg["lamps"].items():
        area = sum(p.area for o in bpy.data.objects if o.get("lamp") == name for p in o.data.polygons)
        lamps[name] = spec["lumens"] / 13500 / (math.pi * area)
    (out / "lamps.json").write_text(json.dumps(lamps))


# ---------------------------------------------------------------- helpers for furniture

def apply_transform(o):
    """Moves an object's own position and rotation into its points, so it sits at the origin again."""
    o.data.transform(o.matrix_basis); o.matrix_basis = Matrix(); o.data.update(); return o


def pillow_box(name, plan, thick, mat, crown=0.01, edge=0.02, cells=0.02, wrinkle=0.0, corner=None, bulge=0.0, seed=1, **kw):
    """A stuffed rectangle lying flat, underside at z=0: fully rounded sides, rounded corners seen from above, a slightly
    domed top. `edge` rounds the sides (at most half the thickness), `bulge` pushes the sides out, `wrinkle` adds soft creases."""
    from mathutils import noise
    w, d = plan; edge = min(edge, thick / 2); corner = max(corner or edge, edge * 1.01); bm = bmesh.new()
    def outline(inset):                                    # a rounded rectangle, always the same number of points
        r = max(corner - inset, 0.0005); hw, hd = w / 2 - inset - r, d / 2 - inset - r; pts = []
        nx, ny = max(2, round((w - 2 * corner) / cells)), max(2, round((d - 2 * corner) / cells))
        for cx, cy, a0, run, n in ((hw, -hd, -90, (0, 1), ny), (hw, hd, 0, (-1, 0), nx), (-hw, hd, 90, (0, -1), ny), (-hw, -hd, 180, (1, 0), nx)):
            for i in range(7): a = math.radians(a0 + 15 * i); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            length = 2 * (hd if run[0] == 0 else hw); x, y = pts[-1]
            for i in range(1, n): pts.append((x + run[0] * length * i / n, y + run[1] * length * i / n))
        return pts
    side = [(edge * (1 - math.sin(math.radians(a))), edge * (1 - math.cos(math.radians(a)))) for a in (0, 22, 45, 68, 90)]     # inset, height
    walls = [(0, edge + (thick - 2 * edge) * k / 4) for k in range(1, 4)] if thick - 2 * edge > 1e-4 else []
    levels = side + walls + [(i, thick - z) for i, z in reversed(side)]
    push = lambda z: bulge * math.sin(math.pi * z / thick)
    dome = lambda x, y: crown * max(0, 1 - (2 * x / w) ** 2) * max(0, 1 - (2 * y / d) ** 2)
    def lift(x, y, z):
        if z < thick / 2: return z
        k = (z / thick) ** 3; z += dome(x, y) * k
        return z + (wrinkle * noise.noise(Vector((x * 9, y * 4, seed))) * k if wrinkle else 0)
    rings = [[bm.verts.new((x, y, lift(x, y, z))) for x, y in outline(i - push(z))] for i, z in levels]; n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    for ring, z in ((rings[0], 0), (rings[-1], thick)):    # the flat faces: rings shrinking to the middle
        last = ring; steps = max(2, round((min(w, d) / 2 - edge) / cells))
        for s in range(1, steps):
            k = 1 - s / steps; new = [bm.verts.new((v.co.x * k, v.co.y * k, 0)) for v in ring]
            for v in new: v.co.z = lift(v.co.x, v.co.y, z)
            for i in range(n):
                q = (last[i], last[(i + 1) % n], new[(i + 1) % n], new[i]); bm.faces.new(q if z else q[::-1])
            last = new
        c = bm.verts.new((0, 0, lift(0, 0, z)))
        for i in range(n): q = (last[i], last[(i + 1) % n], c); bm.faces.new(q if z else q[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); smooth(o, 80); return o
