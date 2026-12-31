"""The walls as lamps: how all light indoors is baked. bake.py runs this for every room of the house and keeps the old way for the yard.

In a dim hall hardly any ray ever finds a window, so light measured there was all grain, and the denoiser turned that into dirt. Here every light takes two rounds:
1. The light on all surfaces of all rooms is measured roughly, at points a hand's width apart, and softened.
2. Then every matte surface gives off just that light, for rays that come from another matte surface. A ray knows at once how bright what it hits is, instead of looking on for a window.
   So the light at finer points, on the probes, and, where a light has its own room, at every texel, comes out with hardly any grain.
pipeline/soft.py works out the light maps from the points. The texels only add what is really sharper than the points show, such as the shadow of a chair.

Light from other rooms, closed shades, and open outside doors has no sharp edges and is measured at points only.
"""
import json, math, os, subprocess, time
import bpy, numpy as np
from .oidn import denoise
COARSE, FINE, SIZE = 0.09, 0.06, 0.001                         # meters between two points in the first and the second round, and how large the triangle of a point is
METHOD = "walls-1"                                              # change it when light comes out differently, so that --resume keeps no old results


def pick(folder, step):
    """One open texel for every little cube of space and side of a surface: the one that lies least in the shade."""
    P, N = (np.fromfile(folder / f"{k}.guide", np.float32).reshape(-1, 3) for k in ("position", "normal")); N = N * 2 - 1; used = np.abs(np.linalg.norm(N, axis=1) - 1) < 0.2; ao = np.fromfile(folder / "ao.guide", np.float32)
    i = np.flatnonzero(used & (np.fromfile(folder / "hidden.guide", np.uint8) == 0) & (np.fromfile(folder / "share.guide", np.float32) > 0.95)); p, n = P[i], N[i]; side = np.abs(n).argmax(1); side = side * 2 + (np.take_along_axis(n, side[:, None], 1)[:, 0] > 0)
    k = np.floor((p - p.min(0)) / step).astype(np.int64); k = ((k[:, 0] << 40) | (k[:, 1] << 20) | k[:, 2]) * 6 + side; o = np.lexsort((-ao[i], k)); at = i[o[np.r_[True, np.diff(k[o]) != 0]]]
    return at, P[at], N[at] / np.linalg.norm(N[at], axis=1, keepdims=True)


def dots(p, n):
    """A tiny triangle for every point: corners and triangles."""
    p, n = p.astype(float), n.astype(float); a = np.where(np.abs(n[:, 2:]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]); u = np.cross(a, n); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(n, u); q = p + n * 0.0006
    return np.stack([q + SIZE * (u * np.cos(t) + v * np.sin(t)) for t in (0, 2.0944, 4.18879)], 1).reshape(-1, 3), np.arange(len(p) * 3).reshape(-1, 3)


class Cloud:
    """Many tiny white shapes in one mesh, because Cycles sets the whole house up again for every baked object. No ray ever sees them."""
    def __init__(self, parts):
        verts = np.concatenate([v for v, _ in parts]).astype(np.float32); first = np.cumsum([0, *(len(v) for v, _ in parts)]); tris = np.concatenate([t + f for (_, t), f in zip(parts, first)]).astype(np.int32)
        me = bpy.data.meshes.new("cloud"); me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.ravel()); me.loops.add(tris.size); me.loops.foreach_set("vertex_index", tris.ravel()); me.polygons.add(len(tris)); me.polygons.foreach_set("loop_start", np.arange(0, tris.size, 3, dtype=np.int32)); me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.ones(len(tris), bool)); c = me.color_attributes.new("E", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = c; me.color_attributes.render_color_index = 0
        m = bpy.data.materials.get("cloud") or bpy.data.materials.new("cloud"); s = m.node_tree.nodes["Principled BSDF"]; s.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1); s.inputs["Specular IOR Level"].default_value = 0; me.materials.append(m)
        self.o = bpy.data.objects.new("cloud", me); bpy.context.scene.collection.objects.link(self.o); self.cuts = first
        for vis in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"): setattr(self.o, vis, False)
    def read(self):
        """The light on every corner, one array for each part."""
        a = np.empty(self.cuts[-1] * 4, np.float32); self.o.data.color_attributes["E"].data.foreach_get("color", a); a = a.reshape(-1, 4)[:, :3] * math.pi
        return [a[i:j] for i, j in zip(self.cuts, self.cuts[1:])]
    def remove(self): me = self.o.data; bpy.data.objects.remove(self.o); bpy.data.meshes.remove(me)


def glow(m, img):
    """Seen by a ray that comes from a matte surface, this material gives off the light in img. Everything else sees it as it is. Metal, and cloth and glass, which let light through, stay as they are.
    Returns two switches: whether it glows at all, and how strongly."""
    nt = m.node_tree; new, link = nt.nodes.new, nt.links.new; p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None); out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not p or not out or not out.inputs[0].links or any(n.type in ("BSDF_TRANSLUCENT", "BSDF_TRANSPARENT", "BSDF_GLASS", "EMISSION") for n in nt.nodes) or p.inputs["Metallic"].links or p.inputs["Metallic"].default_value > 0.5: return None
    t, uv, e, path, on, mix, mul = new("ShaderNodeTexImage"), new("ShaderNodeUVMap"), new("ShaderNodeEmission"), new("ShaderNodeLightPath"), new("ShaderNodeMath"), new("ShaderNodeMixShader"), new("ShaderNodeVectorMath")
    t.image = img; uv.uv_map = "Lightmap"; link(uv.outputs[0], t.inputs[0]); mul.operation = "MULTIPLY"; link(t.outputs[0], mul.inputs[0]); b = p.inputs["Base Color"]
    if b.links: link(b.links[0].from_socket, mul.inputs[1])
    else: mul.inputs[1].default_value = b.default_value[:3]
    link(mul.outputs[0], e.inputs[0]); e.inputs[1].default_value = 0; on.operation = "MULTIPLY"; on.inputs[1].default_value = 0; link(path.outputs["Is Diffuse Ray"], on.inputs[0]); link(on.outputs[0], mix.inputs[0])
    link(out.inputs[0].links[0].from_socket, mix.inputs[1]); link(e.outputs[0], mix.inputs[2]); link(mix.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"
    for n in nt.nodes: n.select = n.name == "BAKE"
    nt.nodes.active = nt.nodes["BAKE"]; return on.inputs[1], e.inputs[1]


def tool(root, name, *args): return subprocess.Popen([str(root / "pipeline" / name), *map(str, args)], env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})


def run(G, targets, layers):
    """targets: the light maps to bake. G: everything in bake.py. Bakes the layers into them and into all probes indoors."""
    cfg, scene, L, OUT, ROOT, A = (G[k] for k in ("cfg", "scene", "L", "OUT", "ROOT", "A")); run_bake, read, pose, atlas_objs, images, inner, reach, missing, stamp_of = (G[k] for k in ("run_bake", "read", "pose", "atlas_objs", "images", "inner", "reach", "missing", "stamp_of"))
    t0 = time.time(); say = lambda *t: print(f"[{time.time() - t0:5.0f}s]", *t, flush=True); maps = OUT / "lightmaps"; d = OUT / "walls"; d.mkdir(exist_ok=True); home = lambda a: cfg["chunks"][G["HOME"][a]]["zones"]
    probes = {v: q for v, q in G["probes"].items() if cfg["zones"][v].get("indoor")}; rays = A.samples; rough = max(A.samples * 3 // 8, 16)
    shine = [a for a in atlas_objs if G["indoors"](a) and not a.endswith("-in")]; got = [pick(maps / a, COARSE)[1:] for a in shine]; P, N = (np.concatenate([g[i] for g in got]).astype(np.float32) for i in (0, 1)); P.tofile(d / "p.f32"); N.tofile(d / "n.f32")
    small = {a: cfg["atlases"][a] // (2 if cfg["atlases"][a] >= 1024 else 1) for a in shine}
    if tool(ROOT, "nearby.py", d, *(f"{maps / a}:{cfg['atlases'][a]}:{small[a]}" for a in shine)).wait(): raise SystemExit("nearby.py failed")
    T = dict(np.load(d / "tables.npz")); say(f"{len(P)} points in {len(shine)} light maps give off light"); lit, switches = {}, []
    for a in shine:
        lit[a] = bpy.data.images.new(f"glow-{a}", small[a], small[a], alpha=True, float_buffer=True); lit[a].colorspace_settings.name = "Non-Color"
        for m in {s.material for s in atlas_objs[a][0].material_slots}:
            if s := glow(m, lit[a]): switches.append(s)
    everywhere = Cloud([dots(P, N)]); finer, count = {}, 0
    for a in targets: at, p, n = pick(maps / a, FINE); at.astype(np.int32).tofile(maps / a / "points.at"); finer[a] = dots(p, n); count += len(at)
    say(f"{count} finer points in {len(targets)} light maps, {len(probes)} grids of probes"); clouds = {}
    balls = {v: (np.array([c.co for c in q[0].data.vertices], np.float32), np.array([f.vertices[:] for f in q[0].data.polygons], np.int32)) for v, q in probes.items()}

    def walls(on, power=1):
        for a, b in switches: a.default_value = on; b.default_value = power / math.pi
    def main(layer, a):
        """Whether this light has sharp shadows here: daylight, and lamps in their own rooms."""
        return "+" not in layer and (layer.startswith("day-") or cfg["zone_of"].get(cfg["lamps"][layer[5:]]["room"], "outside") in home(a))
    def dressed(inside, opened, ajar): G["ajar"] = ajar; pose(cfg, lambda e: G["arrange"](e, inside, opened))
    def valid(layer, a): have = G["records"]().get(layer, {}).get(a); return bool(have) and have[0] == stamp_of(a) and have[2:] == [METHOD] and (maps / a / f"{layer}.points").exists()

    after, waiting = [], []
    def settle():
        """The light maps are only done once soft.py has worked them out. Until then nothing goes into the records, so an interrupted bake does them again."""
        for work, done in waiting:
            if work and work.wait(): raise SystemExit("soft.py failed")
            r = G["records"]()
            for layer, some in done.items(): r[layer] = {**r.get(layer, {}), **{a: [stamp_of(a), G["want"](layer), METHOD] for a in some}}
            (OUT / "baked.json").write_text(json.dumps(r))
            for layer, some in done.items():
                for a in some:
                    if "RAW" not in os.environ: (maps / a / f"{layer}.fine").unlink(missing_ok=True)      # RAW=1 keeps it, to try changes to soft.py without a new bake
                    if (maps / a / f"{layer}.rgb16f").exists(): (maps / a / f"{layer}.stamp").write_text(stamp_of(a))
        waiting.clear()
    def flush():
        settle(); jobs, done = [], {}
        for layer, a, some in after: done.setdefault(layer, set()).add(a); jobs += [maps / a, cfg["atlases"][a], layer, layer.partition("+")[0] if "+" in layer else "-"] if some else []
        if after: waiting.append((tool(ROOT, "soft.py", *jobs) if jobs else None, done)); after.clear()

    order = sorted(layers, key=lambda l: (not l.startswith("day-"), "+" in l)); todo = {l: missing(l) & set(targets) for l in order}; extra = {}
    for l in order:                                                # what a door or a shade changes is worked out from the points of the daylight without it
        b = l.partition("+")[0]
        if "+" in l and (some := {a for a in todo[l] if a not in todo.get(b, ()) and not valid(b, a)}): extra.setdefault(b, set()).update(some)
    order = [b for b in extra if b not in order] + order; stage = None
    for i, layer in enumerate(order):
        homes = {G["HOME"][a] for a in todo.get(layer, ())}; need = todo.get(layer, set()) | extra.get(layer, set()); vols = [v for v in probes if layer in todo and reach(layer, v) and (not A.resume or any(v in cfg["chunks"][c]["zones"] for c in homes))]
        if not need and not vols: say(layer, "is there already"); continue
        t = time.time(); base, _, opened = layer.partition("+"); kind, _, name = base.partition("-"); ajar = cfg["lamps"][name].get("inside", "") if kind == "lamp" else ""; k = 1 / cfg["times"][name]["scale"] if kind == "day" else 100.0      # night is a million times dimmer than noon, so bake at a steady level and scale after
        if stage not in (None, kind + str(bool(opened))) or len(after) > 14: flush()          # small batches: soft.py needs less memory at once, and an interrupted bake loses little
        stage = kind + str(bool(opened))
        def light(what): L.off(); {"sky": lambda: L.sky(name, k), "sun": lambda: L.sunlight(name, k), "lamp": lambda: L.lamp(name, k)}[what]()
        dressed(False, opened, ajar); walls(0); light("lamp" if kind == "lamp" else "sky")
        if kind == "day": L.sunlight(name, k)
        scene.cycles.samples = rough; run_bake([everywhere.o], {"DIRECT", "INDIRECT"}, target="VERTEX_COLORS"); e = everywhere.read()[0].reshape(-1, 3, 3).mean(1)
        e = np.minimum(e, 30 * np.einsum("pk,pkc->pc", T["w"], np.minimum(e, np.percentile(e, 99.99))[T["near"]]) + 1e-9); e = np.einsum("pk,pkc->pc", T["w"], e[T["near"]]).astype(np.float32)
        for a, img in lit.items(): v = np.einsum("tk,tkc->tc", T[a + "_w"], e[T[a + "_near"]])[T[a + "_at"]]; img.pixels.foreach_set(np.hstack([v, np.ones((len(v), 1), np.float32)]).astype(np.float32).ravel()); img.update()
        t1 = time.time()
        # Only sky light and what the sun does indirectly are baked, its direct light is live. Blender counts light that a wall gives off as direct light. So the sun is a round of its own, in which
        # the walls are black: it only finds what bounced off things that do not glow, like the ground outside. All the rest is in the glow of the walls.
        steps = [("sky", {"DIRECT", "INDIRECT"}, 1), ("sun", {"INDIRECT"}, 0)] if kind == "day" else [("lamp", {"DIRECT", "INDIRECT"}, 1)]; found, texels = {}, {}
        for inside in (False, True):
            here = [("map", a) for a in targets if a in need and inner(a) == inside] + [("probe", v) for v in vols if inner(v) == inside]
            if not here: continue
            q = tuple(here)
            if q not in clouds:
                if len(clouds) > 3: clouds.pop(next(iter(clouds))).remove()
                clouds[q] = Cloud([finer[n] if what == "map" else balls[n] for what, n in here])
            dressed(inside, opened, ajar)
            for what, passes, power in steps:
                light(what); walls(1, power); scene.cycles.samples = rays; run_bake([clouds[q].o], passes, target="VERTEX_COLORS")
                for key, v in zip(here, clouds[q].read()): found[key] = found.get(key, 0) + v / k
                scene.cycles.samples = rays // 2 if kind == "day" else rays
                for key, a in here:
                    if key == "map" and a in todo.get(layer, ()) and main(layer, a): run_bake(atlas_objs[a], passes, use_clear=True); texels[a] = texels.get(a, 0) + read(images[a])[..., :3] * (math.pi / k)
        t2 = time.time()
        for (key, n), v in found.items():
            if key == "probe":
                _, fit, many, per = probes[n]; f = OUT / "probes" / n; f.mkdir(parents=True, exist_ok=True); sh = G["possible"](np.einsum("ck,pkr->pcr", fit, v.reshape(many, per, 3))); G["unstick"](sh, G["blocked"][n]).astype(np.float32).tofile(f / f"{layer}.sh32f"); continue
            v = v.reshape(-1, 3, 3).mean(1)
            if not np.isfinite(v).all(): raise SystemExit(f"bad bake: {layer} {n}")
            v.astype(np.float32).tofile(maps / n / f"{layer}.points")
            if n not in todo.get(layer, ()): continue
            dark = v.max() <= 0 or kind == "lamp" and np.percentile(v, 99.9) < 2e-7; stamp = maps / n / f"{layer}.stamp"
            if dark:
                for f in (stamp, stamp.with_suffix(".rgb16f")): f.unlink(missing_ok=True)      # this light never gets here
                if kind == "day": raise SystemExit(f"bad bake: {layer} {n} is black")
            else:
                stamp.unlink(missing_ok=True); (maps / n / f"{layer}.fine").unlink(missing_ok=True)
                if n in texels: rgb = G["refill"](texels.pop(n), n); peak = np.percentile(rgb, 99.9) or 1; G["clear"](denoise(rgb / peak, G["aux"][n]) * peak, n).astype(np.float16).tofile(maps / n / f"{layer}.fine")
            after.append((layer, n, not dark))
            while len(G["TABLES"]) > 1: G["TABLES"].pop(next(iter(G["TABLES"])))
            G["CLEAN"].clear()
        say(f"{i + 1}/{len(order)} {layer}: walls {t1 - t:.0f}s, light {t2 - t1:.0f}s, cleaning {time.time() - t2:.0f}s, {len(need)} light maps, {len(vols)} grids")
    flush(); settle(); walls(0); everywhere.remove()
    for c in clouds.values(): c.remove()
    say("all light indoors")
