"""Bakes one scene into light layers.

    blender -b build/<scene>/scene.blend -P pipeline/bl/bake.py -- <scene config> [--samples N] [--only layer,layer]
    pipeline/run.sh house bake [--rooms kitchen,nook] [--samples N] [--only layer,layer]
    --live: waits for furniture that moves, see bl/live.py

For every layer and atlas: lightmaps/<atlas>/<layer>.rgb16f holds irradiance (half float RGB, bottom row first).
probes/<volume>/<layer>.sh16f holds irradiance as 9 spherical harmonic terms per probe.
Layers: day-<time>, lamp-<name>, each also as <layer>+open with the door open.

Rooms are baked with the walls as lamps (bl/walls.py), the yard and the two older scenes by the loop at the end of this file. A lamp is baked into the rooms that can see its own. The insides of closets, fridges, and ovens
have a light map of their own (<chunk>-in), lit with their doors open. An outside door adds the layers day-<time>+<door>,
and the shades or curtains of a room the layers day-<time>+shades-<room>, except at night, when so little comes in that the browser simply takes the right share of it away.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import argparse, fcntl, hashlib, json, math, os, pathlib, subprocess, sys, time
import bmesh, bpy, numpy as np, OpenImageIO as oiio
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import ROOT, join, use_gpu
from bl.lights import Lights
from bl.oidn import denoise
from bl.walls import METHOD as WALLS, run as walls

ap = argparse.ArgumentParser()
ap.add_argument("config"); ap.add_argument("--samples", type=int, default=1024); ap.add_argument("--only", default=""); ap.add_argument("--rooms", default=""); ap.add_argument("--survey", action="store_true"); ap.add_argument("--resume", action="store_true"); ap.add_argument("--alone", action="store_true"); ap.add_argument("--maps", default="", help="for tries: only these light maps and no probes, or probes for only those"); ap.add_argument("--live", action="store_true"); ap.add_argument("--batch", action="store_true")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
cfg = json.loads(pathlib.Path(A.config).read_text())
OUT = ROOT / "build" / cfg["id"]
HOUSE = "chunks" in cfg; mine = set(A.rooms.split(",")) if A.rooms else set(cfg.get("chunks", ()))
if HOUSE:
    from bl.whole import gather, pose
    unknown = mine - set(cfg["chunks"])
    if unknown: raise SystemExit(f"no such room: {', '.join(unknown)}")
    bpy.ops.wm.read_factory_settings(use_empty=True); gather(sorted(mine) if A.alone else sorted({"outside", *mine, *(cfg["zones"][q]["chunk"] for z, v in cfg["zones"].items() if v["chunk"] in mine for q, much in cfg["see"].get(z, {}).items() if much > 2e-5 and q in cfg["zones"])}))      # only what can be seen from these rooms. alone: not even that, for daylight in the yard, which nothing indoors changes
    bpy.context.scene.render.use_simplify = True; bpy.context.scene.cycles.texture_limit_render = "256" if A.live else "512"      # light bouncing off a floor needs no fine grain, and memory is short
   
    HOME = {a: c for c, v in cfg["chunks"].items() for a in v["atlases"]}; indoors = lambda a: HOME[a] != "outside"; TARGETS = {a for a in cfg["atlases"] if HOME[a] in mine and (not A.maps or a in A.maps.split(","))}; NEW = not A.live and any(map(indoors, TARGETS)) or A.maps == "probes" and mine != {"outside"}      # NEW: with the walls as lamps
    loaded = {c for c in cfg["chunks"] if any(o.get("atlas") in cfg["chunks"][c]["atlases"] for o in bpy.data.objects)} if NEW else set(); cfg["atlases"] = {a: n for a, n in cfg["atlases"].items() if a in TARGETS or HOME[a] in loaded and indoors(a) and not a.endswith("-in")}; cfg["probes"] = {z: v for z, v in cfg["probes"].items() if cfg["zones"][z]["chunk"] in mine}
    if A.maps: cfg["probes"] = cfg["probes"] if A.maps == "probes" else {}
GPU = open(ROOT / "build" / "gpu.lock", "a")
def gpu(on):
    """The house takes hours, so it holds the GPU for one light map at a time and lets others have it in between."""
    if not HOUSE: return
    if on: fcntl.flock(GPU, fcntl.LOCK_EX)
    else: fcntl.flock(GPU, fcntl.LOCK_UN); time.sleep(0.1)
scene = bpy.context.scene; stamp_of = cfg["stamps"].get if HOUSE else {a: hashlib.sha1((OUT / "scene.glb").read_bytes()).hexdigest() for a in cfg["atlases"]}.get      # which build this light belongs to


def bake_nodes(size_by_atlas):
    """Gives each atlas its own image and its own copy of each material, so shared materials bake correctly."""
    images = {}
    for atlas, size in size_by_atlas.items():
        img = bpy.data.images.new(f"bake-{atlas}", size, size, alpha=True, float_buffer=True); img.colorspace_settings.name = "Non-Color"
        images[atlas] = img
        copies = {}
        for o in bpy.data.objects:
            if o.get("atlas") != atlas:
                continue
            o.data.uv_layers.active = o.data.uv_layers["Lightmap"]
            for slot in o.material_slots:
                if slot.material.name not in copies:
                    m = slot.material.copy(); copies[slot.material.name] = m
                    n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; n.name = "BAKE"
                    uv = m.node_tree.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
                    # A weave is far finer than a light map. Baked with it, the light turns to noise. The browser adds the bumps.
                    for t in m.node_tree.nodes:
                        if t.type == "BSDF_PRINCIPLED":
                            for l in list(t.inputs["Normal"].links): m.node_tree.links.remove(l)
                    for t in m.node_tree.nodes:       # keep surface textures on uv0
                        if t.type == "TEX_IMAGE" and t.name != "BAKE":
                            m.node_tree.links.new(uv.outputs[0], t.inputs[0])
                        t.select = False
                    n.select = True; m.node_tree.nodes.active = n
                slot.material = copies[slot.material.name]
    return images


def run_bake(objs, passes, **kw):
    for o in bpy.context.view_layer.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    gpu(True); bpy.ops.object.bake(type="DIFFUSE", pass_filter=passes, **kw); gpu(False)


def read(img):
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


# ---------------------------------------------------------------- probes

def sh_basis(n):
    x, y, z = n.T
    return np.stack([0.282095 * np.ones_like(x), 0.488603 * y, 0.488603 * z, 0.488603 * x, 1.092548 * x * y,
                     1.092548 * y * z, 0.315392 * (3 * z * z - 1), 1.092548 * x * z, 0.546274 * (x * x - y * y)], -1)


def probe_mesh(name, v):
    """One tiny white ball per probe. Irradiance baked on its vertices is fitted to SH."""
    ico = bmesh.new(); bmesh.ops.create_icosphere(ico, subdivisions=2, radius=0.004)
    pts = np.array([p.co for p in ico.verts]); tris = [[q.index for q in f.verts] for f in ico.faces]; ico.free()
    lo, hi, n = (np.array(v[k], float) for k in ("min", "max", "count")); n = n.astype(int)
    grid = np.stack(np.meshgrid(*[np.linspace(lo[i], hi[i], n[i]) for i in range(3)], indexing="ij"), -1)
    centers = grid.transpose(2, 1, 0, 3).reshape(-1, 3)         # x fastest, then y, then z
    verts = (centers[:, None] + pts[None]).reshape(-1, 3)
    faces = [[i + k * len(pts) for i in t] for k in range(len(centers)) for t in tris]
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    c = me.color_attributes.new("E", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = c
    me.color_attributes.render_color_index = 0
    m = bpy.data.materials.new(name)
    p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1); p.inputs["Specular IOR Level"].default_value = 0
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    for vis in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
        setattr(o, vis, False)
    basis = sh_basis(pts / np.linalg.norm(pts, axis=1, keepdims=True))
    return o, np.linalg.pinv(basis), len(centers), len(pts)


def bake_probes(o, fit, count, per, passes):
    run_bake([o], passes, target="VERTEX_COLORS")
    a = np.empty(count * per * 4, np.float32); o.data.color_attributes["E"].data.foreach_get("color", a)
    e = a.reshape(count, per, 4)[..., :3] * math.pi
    return possible(np.einsum("ck,pkr->pcr", fit, e))            # probe, coefficient, rgb


def possible(sh):
    """Where only a few rays find a dim light, one side of a probe catches it and the next one does not. Nine colors turn that into light far below
    zero on the other sides, which takes the red out of the moonlight there. Fitted to 42 sides, even a single point of light never goes lower than 0.25 of the average, so
    whatever does is made softer until it fits. The average stays, and so does all light that is possible."""
    i = np.arange(256) + 0.5; z = 1 - i / 128; r = np.sqrt(1 - z * z); t = np.pi * (1 + 5 ** 0.5) * i; mean = sh[:, :1] * 0.282095
    low = np.einsum("nc,pcr->pnr", sh_basis(np.stack([r * np.cos(t), r * np.sin(t), z], -1))[:, 1:], sh[:, 1:]).min(1, keepdims=True)
    soft = np.where(low < -1.25 * mean, 1.25 * mean / np.maximum(-low, 1e-30), 1).clip(0, 1).min(2, keepdims=True)
    return np.concatenate([sh[:, :1], sh[:, 1:] * soft], 1)


def survey():
    """Measures how much of every lamp reaches every room, with all doors open, so that light nobody could see is not baked, loaded, or drawn."""
    grid, zone = [], []
    for z, v in cfg["probes"].items():
        lo, hi = np.array(v["min"]), np.array(v["max"]); n = np.clip(np.ceil((hi - lo) / 0.8).astype(int) + 1, 2, 7)
        for k in np.ndindex(*n): grid.append(lo + (hi - lo) * np.array(k) / (n - 1)); zone.append(z)
    ico = bmesh.new(); bmesh.ops.create_icosphere(ico, subdivisions=1, radius=0.004); pts = np.array([p.co for p in ico.verts]); tris = [[q.index for q in f.verts] for f in ico.faces]; ico.free()
    o, _, _, _ = probe_mesh("survey", dict(min=[0, 0, 0], max=[1, 1, 1], count=[2, 2, 2])); me = o.data; me.clear_geometry(); me.from_pydata((np.array(grid)[:, None] + pts[None]).reshape(-1, 3).tolist(), [], [[i + k * len(pts) for i in t] for k in range(len(grid)) for t in tris])
    c = me.color_attributes.get("E") or me.color_attributes.new("E", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = c; pose(cfg, lambda e: 0 if e.get("outdoors") else 1); scene.cycles.samples = 256; zone = np.array(zone); out = {}
    for name, l in cfg["lamps"].items():
        if l["lumens"] <= 0 or not l.get("radiance"): continue
        L.off(); L.lamp(name, 100.0); run_bake([o], {"DIRECT", "INDIRECT"}, target="VERTEX_COLORS"); a = np.empty(len(grid) * len(pts) * 4, np.float32); me.color_attributes["E"].data.foreach_get("color", a)
        e = a.reshape(len(grid), len(pts), 4)[..., :3].mean(-1) * math.pi / 100; e = np.stack([e.mean(1), e.max(1)], 1); out[name] = {z: [float(e[zone == z, 0].mean()), float(e[zone == z, 1].max())] for z in cfg["probes"]}
        print(f"{name:28s}", " ".join(f"{z}:{v[0] * 1e6:.1f}/{v[1] * 1e6:.0f}" for z, v in sorted(out[name].items(), key=lambda q: -q[1][0]) if v[0] > 1e-7), flush=True)
    (OUT / "reach.json").write_text(json.dumps(out)); sys.exit()


# ---------------------------------------------------------------- main

print("device", use_gpu())
scene.cycles.use_denoising = False; scene.cycles.use_adaptive_sampling = False
scene.cycles.max_bounces = 16; scene.cycles.diffuse_bounces = 12; scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
scene.cycles.sample_clamp_indirect = 0; scene.cycles.blur_glossy = 1.0
scene.render.bake.margin = 6; scene.render.bake.margin_type = "ADJACENT_FACES"
if A.survey: L = Lights(cfg); survey()
images = bake_nodes(cfg["atlases"])
L = Lights(cfg)                                                # after bake_nodes, which gives light maps copies of their materials: a screen that is part of a room stayed dark otherwise
# One mesh per atlas: Cycles sets the whole scene up again for every baked object.
for o in bpy.data.objects:
    if o.get("atlas") in cfg["atlases"]:
        if HOUSE and o.parent: m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
        o.data = o.data.copy()
        o.data.uv_layers[0].name = "UVMap"
if A.live:                                                     # which piece of furniture every point belongs to, for bl/live.py
    from bl.live import mark; mark(cfg)
atlas_objs = {a: [join(f"atlas-{a}", [o for o in bpy.data.objects if o.get("atlas") == a])] for a in cfg["atlases"]}
for (o,) in atlas_objs.values():
    m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world = Matrix()      # or it keeps the turn of its first piece, and all directions in guides() are turned with it
    o.data.uv_layers.active = o.data.uv_layers["Lightmap"]
probes = {k: probe_mesh(f"probe-{k}", v) for k, v in cfg["probes"].items()}
door = bpy.data.objects[cfg["door"]["object"]] if cfg.get("door") else None


def guides(atlas, o):
    """Position and normal of every texel. Neighbors in the atlas are often far apart in the room."""
    scene.cycles.samples = 1; out = []
    for kind in ("POSITION", "NORMAL"):
        run = dict(normal_space="OBJECT") if kind == "NORMAL" else {}
        for x in bpy.context.view_layer.objects:
            x.select_set(x is o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type=kind, use_clear=True, margin=0, **run)
        a = read(images[atlas])[..., :3]
        d = OUT / "lightmaps" / atlas; d.mkdir(parents=True, exist_ok=True)
        a.astype(np.float32).tofile(d / f"{kind.lower()}.guide")        # pack.py smooths thin pieces with these
        out.append((a - a.min((0, 1))) / np.maximum(np.ptp(a, axis=(0, 1)), 1e-6) if kind == "POSITION" else a * 2 - 1)
    return out


def slivers(atlas):
    """Texels that hold the narrow underside of a lap or a shingle. One of them would darken a whole texel, twenty times as wide as the real edge.
    They take the direction of the faces on both sides, and their light too."""
    n = aux[atlas][1]; used = np.linalg.norm(n, axis=-1) < 1.2; out = np.zeros_like(used); fixed = n.copy()
    for axis in (0, 1):
        for reach in (1, 2):                                       # an edge can fall between two texels
            for d in (1, -1):
                p, q = np.roll(n, d, axis), np.roll(n, -d * reach, axis); both = used & np.roll(used, d, axis) & np.roll(used, -d * reach, axis) & ((p * q).sum(-1) > 0.97) & ((p * n).sum(-1) < 0.5)
                fixed[both] = p[both]; out |= both
    aux[atlas] = (aux[atlas][0], fixed); ((fixed + 1) / 2).astype(np.float32).tofile(OUT / "lightmaps" / atlas / "normal.guide"); return out


METHOD = "10"                                                 # change it when guides(), slivers(), buried(), or refill() change, so that no old results are used
def method(atlas): return METHOD + ("-dashes" if atlas == "outside" else "")      # dashes() only looks at the walls outdoors
GRID, SHARE = (-0.4, -0.2, 0.0, 0.2, 0.4), {}
def covered(p, n):
    """Whether a spot on a surface lies inside something else."""
    side = n.orthogonal().normalized(); start = p + n * 0.0001; back = 0      # a print lies 0.3 mm in front of its board
    for d in (n, n + side * 1.3, n - side * 0.6 + n.cross(side) * 1.1):
        hit = solids.ray_cast(start, d.normalized(), 0.3); back += hit[1] is not None and (hit[1].dot(d) > 0 or hit[3] < 0.004)      # trim sits half a millimeter off the wall
    return back >= 2


def dashes(ao, pos, normal, used):
    """Rows of texels on a wall that are much darker than the same wall right above and below. A board of siding is five texels high. Where a row happens to run along the foot of the
    board above, it is all shadow, while the next stretch of the same board, laid out a hair differently, is not. The browser draws that shadow line itself (laps), evenly."""
    out = np.zeros_like(used)
    for axis in (0, 1):
        for reach in (1, 2):
            for d in (1, -1):
                ok = used & (np.abs(normal[..., 2]) < 0.5)
                for k in (d, -d * reach): ok &= np.roll(used, k, axis) & (np.linalg.norm(np.roll(pos, k, axis) - pos, axis=-1) < 0.09) & ((np.roll(normal, k, axis) * normal).sum(-1) > 0.9)
                out |= ok & (ao < 0.8 * np.minimum(np.roll(ao, d, axis), np.roll(ao, -d * reach, axis)))
    return out


def ndilate(m, n):
    for _ in range(n): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


def buried(atlas, o):
    """Texels hidden inside something else, such as siding behind a door frame. They are black, and
    would bleed out as a dirty edge, so they are refilled from the nearest texel in the open."""
    thin = slivers(atlas) if atlas.startswith("outside") else False
    scene.cycles.samples = 1024; scene.world.light_settings.distance = 0.12      # beside.py compares it, so it must not be grainy
    for x in bpy.context.view_layer.objects:
        x.select_set(x is o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="AO", use_clear=True, margin=0)
    ao = read(images[atlas])[..., 0]; used = np.linalg.norm(aux[atlas][1], axis=-1) < 1.2
    hidden = (ao < 0.12) & used
    # A narrow gap is just as dark but is really seen, so check that rays start inside a solid.
    pos = np.fromfile(OUT / "lightmaps" / atlas / "position.guide", np.float32).reshape(*ao.shape, 3); normal = aux[atlas][1]
    for y, x in np.argwhere(hidden): hidden[y, x] = covered(Vector(pos[y, x]), Vector(normal[y, x]))
    # A texel is a centimeter wide, and the edge of a door trim, a switch plate, or a picture often runs through the middle of one. Its light is then the average of the open part and of
    # blackness under the trim, a dirty line that comes and goes along the edge. So measure how much of it is open. refill() turns it into the light of the open part alone.
    near = ndilate(hidden, 2) & used & ~hidden & (ao < 0.8); share = np.where(hidden, 0, 1).astype(np.float32); steps = [np.zeros_like(pos), np.zeros_like(pos)]; size = np.zeros(ao.shape, np.float32)
    for axis in (0, 1):                                            # which way the surface runs from one texel to the next, from whichever neighbor lies on the same one
        for d in (1, -1):
            e = (np.roll(pos, -d, axis) - pos) * d; ok = used & np.roll(used, -d, axis) & ((np.roll(normal, -d, axis) * normal).sum(-1) > 0.99) & (np.linalg.norm(e, axis=-1) < 3 / cfg["texels"][atlas] if HOUSE else True) & (np.abs(steps[axis]).sum(-1) == 0); steps[axis][ok] = e[ok]
    for y, x in np.argwhere(near):
        p, n, u, v = Vector(pos[y, x]), Vector(normal[y, x]), Vector(steps[1][y, x]), Vector(steps[0][y, x])
        share[y, x] = 1 - sum(covered(p + u * a + v * b, n) for a in GRID for b in GRID) / len(GRID) ** 2
    hidden |= near & (share < 0.35); share[hidden] = 1; SHARE[atlas] = share
    hidden |= thin
    if atlas == "outside": hidden |= dashes(ao, pos, normal, used)
    hidden.astype(np.uint8).tofile(OUT / "lightmaps" / atlas / "hidden.guide"); SHARE[atlas].tofile(OUT / "lightmaps" / atlas / "share.guide"); ao.astype(np.float32).tofile(OUT / "lightmaps" / atlas / "ao.guide"); beside(atlas)
    print(f"  hidden texels {atlas}: {hidden.sum() / max(used.sum(), 1):.1%}")
    return hidden, used & ~hidden


def blur(a, r):
    """Three box blurs, close to a Gaussian. Black beyond the edges. OpenImageIO comes with Blender and does it ten times as fast as numpy, which used to take most of the time of a bake."""
    box = np.ones(2 * r + 1) / (2 * r + 1); k = np.convolve(np.convolve(box, box), box).astype(np.float32); n = len(k); m = n // 2
    b = oiio.ImageBuf(np.ascontiguousarray(np.pad(a.reshape(*a.shape[:2], -1), ((m, m), (m, m), (0, 0))), np.float32))
    for w, h in ((n, 1), (1, n)):
        s = oiio.ImageSpec(w, h, 1, oiio.FLOAT); s.x, s.y = -(w // 2), -(h // 2); q = oiio.ImageBuf(s); q.set_pixels(oiio.ROI(s.x, s.x + w, s.y, s.y + h, 0, 1, 0, 1), k.reshape(h, w, 1)); d = oiio.ImageBuf()
        if not oiio.ImageBufAlgo.convolve(d, b, q, False): raise RuntimeError(d.geterror())
        b = d
    return b.get_pixels(oiio.FLOAT).reshape(b.spec().height, b.spec().width, -1)[m:-m, m:-m].reshape(a.shape)


def beside(atlas):
    """The tables of pipeline/beside.py: which texels lie next to an edge, and which others along the same edge they are averaged with."""
    d = OUT / "lightmaps" / atlas; subprocess.run([str(ROOT / "pipeline/beside.py"), str(d), str(cfg["atlases"][atlas]), str(cfg["texels"][atlas] if HOUSE else 0)], check=True, env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})


def tables(atlas):
    if atlas not in TABLES: q = np.load(OUT / "lightmaps" / atlas / "beside.npz"); TABLES[atlas] = [q[k] for k in ("rim", "rim_near", "rim_w", "hid", "hid_near", "hid_w")]
    return TABLES[atlas]


TABLES, CLEAN, POOL = {}, {}, ThreadPoolExecutor(8)
def refill(rgb, atlas):
    """Light right beside an edge comes from a strip one texel wide, where most of the sky is covered, so it is all grain, and the denoiser would turn that into dark blotches.
    It is averaged along the edge first. Hidden texels get the light of the open ones around them on the same surface."""
    rim, near, w, hid, from_, much = tables(atlas); flat = (rgb / SHARE[atlas][..., None]).reshape(-1, 3).astype(np.float32)
    shade = near_things(atlas); flat /= shade                      # averages would wash the shadow of a knob away. So it is taken out, and put back after them
    use = np.zeros(len(flat), bool); use[near] = True; use[rim] = True; place = np.cumsum(use, dtype=np.int32) - 1; near = place[near]; at = place[rim]; light = flat[use]; cuts = np.linspace(0, len(rim), 65).astype(int)
    def along(v, others=None, most=None):
        """Averages along the edge. others: what counts for texels that do not lie beside one. most: none of the neighbors counts for more than this."""
        now = np.zeros((len(light), v.shape[1]), np.float32) if others is None else others.copy(); now[at] = v; out = np.empty_like(v)
        def part(k): i = slice(cuts[k], cuts[k + 1]); some = now[near[i]]; out[i] = np.einsum("tk,tkc->tc", w[i], some if most is None else np.minimum(some, most[i][:, None]))
        list(POOL.map(part, range(64))); return out
    beside = np.maximum(along(np.ones((len(rim), 1), np.float32)), 1e-6)
    raw = flat[rim]; top = along(raw, light) * 4; a = b = along(raw, light, top)      # where light is rare, one lucky ray must not draw a bright line along a trim. The denoiser drops such dots elsewhere
    grain = np.maximum(along(raw * raw, light * light) - a * a, 0).mean(1, keepdims=True) * (w * w).sum(1, keepdims=True); grain = np.sqrt(np.maximum(along(grain) / beside, 1e-14))
    for _ in range(5): b = along(b, light)                     # farther along the edge, unless the light there really is another one and not only grain
    keep = along(np.clip(np.abs(b - a).mean(1, keepdims=True) / grain / 3 - 1, 0, 1)) / beside; flat[rim] = b * (1 - keep) + a * keep; flat *= shade; new = np.zeros((len(hid), 3), np.float32)
    for k in range(from_.shape[1]): new += flat[from_[:, k]] * much[:, k, None]
    flat[hid] = new
    # The denoiser takes what is grainy beside something clean for a real pattern. So it sees what was cleaned with as much grain as the surface around it has. clear() puts the clean light back.
    # Every texel keeps its own luck, whatever the light is: the noise of two bakes of the same room has to cancel out, see live.py.
    both = np.concatenate([rim, hid]); CLEAN[atlas] = both, flat[both].copy(); mask = np.linalg.norm(aux[atlas][1], axis=-1) < 1.2; mask.ravel()[both] = False; n = mask.shape; part = blur(mask.astype(np.float32), 5) + 1e-6
    grey = flat.mean(1).reshape(n) * mask; usual = blur(grey, 5) / part; much = np.sqrt(np.maximum(blur(grey * grey, 5) / part / np.maximum(usual * usual, 1e-20) - 1, 0)); good = (part > 0.05) & (usual > 0)
    if good.any():
        much = np.clip(np.where(good, much, np.median(much[good & mask]) if (good & mask).any() else 0), 0, 3).ravel()[both, None]
        flat[both] *= np.exp(np.random.default_rng(1).standard_normal((len(flat), 1), np.float32)[both] * np.sqrt(np.log1p(much ** 2)) - np.log1p(much ** 2) / 2)
    return flat.reshape(rgb.shape)


def near_things(atlas):
    """How much darker every texel is because of what stands or hangs close to it."""
    if atlas.startswith("outside"): return np.ones((1, 1), np.float32)
    ao = np.fromfile(OUT / "lightmaps" / atlas / "ao.guide", np.float32) / np.maximum(SHARE[atlas].ravel(), 0.05); return (np.clip(ao, 0.2, 1) ** 0.6)[:, None]


def clear(rgb, atlas):
    """After the denoiser: edges and hidden texels get the clean light of the last refill() back.
    The denoiser loses a few percent of all light, the averages along an edge lose nothing. That step was a bright line beside every trim and picture. So how much it lost is measured along
    the edge and taken from the clean light too, and the outer texels go over into the denoised ones."""
    at, light = CLEAN[atlas]; rgb = rgb.copy(); flat = rgb.reshape(-1, 3); rim, near, w, hid, from_, much = tables(atlas); light = light[:len(rim)]; soft = flat[rim]; cuts = np.linspace(0, len(rim), 65).astype(int)
    one, two = np.zeros(len(flat), np.float32), np.zeros(len(flat), np.float32); one[rim] = soft.mean(1); two[rim] = light.mean(1); lost = np.empty(len(rim), np.float32)
    def part(k): i = slice(cuts[k], cuts[k + 1]); lost[i] = np.einsum("tk,tk->t", w[i], one[near[i]]) / np.maximum(np.einsum("tk,tk->t", w[i], two[near[i]]), 1e-12)
    list(POOL.map(part, range(64))); out = np.clip((np.load(OUT / "lightmaps" / atlas / "beside.npz")["rim_far"] - 1.5) / 2, 0, 1)[:, None]; out = out * out * (3 - 2 * out)
    flat[rim] = light * np.clip(lost, 0.8, 1.1)[:, None] * (1 - out) + soft * out; new = np.zeros((len(hid), 3), np.float32)
    for k in range(from_.shape[1]): new += flat[from_[:, k]] * much[:, k, None]
    flat[hid] = new; return rgb


def known(atlas):
    """The guides of an earlier bake of this very build. Moving furniture (bl/live.py) needs nothing else, and this saves most of the start and half the memory."""
    d = OUT / "lightmaps" / atlas; f = d / "guides.stamp"; n = cfg["atlases"][atlas]
    if not f.exists() or f.read_text() != stamp_of(atlas) + method(atlas): return None
    SHARE[atlas] = np.fromfile(d / "share.guide", np.float32).reshape(n, n)
    p, q = (np.fromfile(d / f"{k}.guide", np.float32).reshape(n, n, 3) for k in ("position", "normal")); q = q * 2 - 1; hidden = np.fromfile(d / "hidden.guide", np.uint8).reshape(n, n) > 0
    return ((p - p.min((0, 1))) / np.maximum(np.ptp(p, axis=(0, 1)), 1e-6), q), (hidden, (np.linalg.norm(q, axis=-1) < 1.2) & ~hidden)


gpu(True); solids = bodies = None
aux, holes = {}, {}
old = {a: known(a) for a in atlas_objs} if HOUSE else {}
lost = [a for a in atlas_objs if not old.get(a)]
for a in old:
    if old[a]: aux[a], holes[a] = old[a]
if lost or probes and not A.live:
    for a in lost: aux[a] = guides(a, atlas_objs[a][0])
    verts, tris = [], []
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.get("atlas") or o.name.startswith("atlas-")):
            base = len(verts); verts += [o.matrix_world @ v.co for v in o.data.vertices]; tris += [[base + i for i in p.vertices] for p in o.data.polygons]
    solids = BVHTree.FromPolygons(verts, tris)
    for o in bpy.data.objects:                      # the neighbors' houses have no light maps, but the probes in them are just as dark
        if o.type == "MESH" and o.get("role") == "dynamic" and o.get("zone") == "outside" and not o.get("atlas"):
            base = len(verts); verts += [o.matrix_world @ v.co for v in o.data.vertices]; tris += [[base + i for i in p.vertices] for p in o.data.polygons]
    bodies = BVHTree.FromPolygons(verts, tris); del verts, tris
    for a in lost: holes[a] = buried(a, atlas_objs[a][0]); TABLES.clear()
    if HOUSE:
        for a in lost: (OUT / "lightmaps" / a / "guides.stamp").write_text(stamp_of(a) + method(a))
for o in bpy.data.objects:                                     # fan blades turn, so they leave no shadow behind
    if o.get("unbaked"): o.hide_render = True
gpu(False)


inner = lambda n: n.endswith("-in") or bool(cfg["zones"].get(n, {}).get("closet"))


def stuck(vol, v):
    """Probes that sit inside a wall or a sofa see no light. They take the average of their neighbors instead,
    or everything near them would turn dark."""
    lo, hi, n = (np.array(v[k], float) for k in ("min", "max", "count")); n = n.astype(int); ico = bmesh.new(); bmesh.ops.create_icosphere(ico, subdivisions=2, radius=1); rays = [p.co.normalized() for p in ico.verts]; ico.free()
    bad = np.zeros(n[::-1], bool); up = [d for d in rays if d.z > 0.1]; rooms = [] if not HOUSE or cfg["zones"][vol].get("indoor") else [z["bounds"] for z in cfg["zones"].values() if z.get("bounds")]
    for k, j, i in np.ndindex(*bad.shape):
        p = Vector(lo + (hi - lo) * np.array([i, j, k]) / np.maximum(n - 1, 1)); back = 0; near = 0
        for d in rays:
            hit = bodies.ray_cast(p, d, 30)
            if hit[0] is not None: back += hit[1].dot(d) > 0; near += hit[3] < 0.05
        bad[k, j, i] = back > 0.22 * len(rays) or near > 0.4 * len(rays)
        # A point of the yard that falls into a room or an attic is dark, and would darken the outside of every door near it.
        if rooms: bad[k, j, i] |= any(all(a - 0.1 < v < b + 0.1 for v, a, b in zip(p, *q)) for q in rooms) or sum(solids.ray_cast(p, d, 30)[0] is None for d in up) < 0.12 * len(up)
    n1 = bad.sum(); bad |= shut_in(vol, lo, hi, bad)
    print(f"  probes {vol}: {n1} of {bad.size} inside something, {bad.sum() - n1} more in closed boxes"); return bad


def shut_in(vol, lo, hi, bad):
    """Probes in a closed cabinet or fridge. They see walls on all sides like any other, but it is dark in there, and they would darken what stands beside it.
    Probes that see each other belong together. The room is the largest such group; small groups are boxes."""
    zone = cfg["zones"].get(vol, {}) if HOUSE else {}; out = np.zeros_like(bad)
    if not zone.get("indoor") or zone.get("closet") or inner(vol): return out
    verts, tris = [], []; span = [(a - 0.5, b + 0.5) for a, b in zip(lo, hi)]
    for o in bpy.data.objects:                      # with the doors of furniture, which are closed while light is baked
        if o.type != "MESH" or not (o.get("atlas") or o.name.startswith("atlas-") or o.get("role") == "dynamic"): continue
        box = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if any(max(c[i] for c in box) < span[i][0] or min(c[i] for c in box) > span[i][1] for i in range(3)): continue
        if o.get("role") == "dynamic" and any(m and m.name.split(".")[0].startswith("glass") for m in o.data.materials): continue
        base = len(verts); verts += [o.matrix_world @ v.co for v in o.data.vertices]; tris += [[base + i for i in p.vertices] for p in o.data.polygons]
    if not tris: return out
    walls = BVHTree.FromPolygons(verts, tris); m = np.array(bad.shape); at = lambda c: Vector(lo + (hi - lo) * np.array(c[::-1]) / np.maximum(m[::-1] - 1, 1))
    ids = {tuple(c): i for i, c in enumerate(np.argwhere(~bad))}; group = list(range(len(ids)))
    def top(i):
        while group[i] != i: group[i] = group[group[i]]; i = group[i]
        return i
    ways = [w for w in np.ndindex(5, 5, 5) if w > (2, 2, 2)]
    for c, i in ids.items():
        for w in ways:
            j = ids.get(tuple(x + y - 2 for x, y in zip(c, w)))
            if j is None or top(i) == top(j): continue
            p, q = at(c), at(tuple(x + y - 2 for x, y in zip(c, w))); d = q - p
            if walls.ray_cast(p, d.normalized(), d.length)[0] is None: group[top(j)] = top(i)
    count = Counter(top(i) for i in ids.values())
    for c, i in ids.items(): out[c] = count[top(i)] < 0.06 * len(ids)
    return out


def unstick(sh, bad):
    a = sh.reshape(*bad.shape, 9, 3).copy(); ok = ~bad
    for _ in range(max(bad.shape)):
        if ok.all() or not ok.any(): break
        total, count = np.zeros_like(a), np.zeros(bad.shape)
        for axis in range(3):
            for d in (1, -1):
                src = [slice(None)] * 3; dst = [slice(None)] * 3; src[axis] = slice(None, -1) if d > 0 else slice(1, None); dst[axis] = slice(1, None) if d > 0 else slice(None, -1); src, dst = tuple(src), tuple(dst)
                total[dst] += a[src] * ok[src][..., None, None]; count[dst] += ok[src]
        new = ~ok & (count > 0); a[new] = total[new] / count[new][:, None, None]; ok |= new
    return a.reshape(sh.shape)


blocked = {} if A.live else {k: stuck(k, v) for k, v in cfg["probes"].items()}
layers = [f"day-{t}" for t in cfg["times"]] + [f"lamp-{n}" for n in cfg["lamps"]]
if door:
    layers += [f"{x}+open" for x in list(layers)]
if A.only:
    layers = [x for x in layers if x in A.only.split(",")]
plants = [o for o in bpy.data.objects if o.get("role") == "plant"]
total = time.time()
def arrange(e, inside, door):
    """How far a thing stands open while light is baked, or None if it is taken away. Insides are lit as if everything in their room were open."""
    if e.get("cover"): return int(bool(door) and e["cover"].get("group") == door and not e["cover"].get("fixed"))   # the shades of a room are all down for the light with that name, and up for all other light
    if door and e.get("door", e["id"]) == door: return 1
    if ajar and e["id"].startswith(ajar + "/"): return 1
    if e.get("unlit"): return None                             # a toilet lid, or the doors in front of a dart board: what they cover would stay black after opening
    if inside and e.get("into"): return None                   # the doors of a closet: two sliding panels that are both open only change places, and a leaf that swings inward cuts a narrow closet in two
    return 1 if inside and not e.get("outdoors") else e.get("start", 0)




REACH = json.loads((OUT / "reach.json").read_text()) if HOUSE and (OUT / "reach.json").exists() else {}
def enough(e): return e is not None and (e[0] > 8e-6 or e[1] > 2.5e-3)      # on average, and in the brightest spot


def reach(layer, target):
    """Whether this light can get to this light map or grid of probes."""
    if not HOUSE: return True
    base, _, door = layer.partition("+"); zones = [target] if target in cfg["probes"] else [z for z in cfg["chunks"][HOME[target]]["zones"] if inner(z) == inner(target)] or cfg["chunks"][HOME[target]]["zones"]
    if door and base.startswith("lamp-"): return target.startswith("outside")      # what the lamps of a garage throw onto the driveway
    if door and target.startswith("outside"): return False        # an open door changes nothing out there
    if door in SHADES: return not inner(target) and any(z == SHADES[door] or joined(z, SHADES[door]) for z in zones)
    if door:                                                       # nor does it behind another door that starts closed, because that one stays closed while this light is baked
        hall = cfg["zone_of"][DOORS[door][0]["room"]]; shut = {e["id"] for e in cfg["opens"] if not e.get("start")}
        return not inner(target) and any(cfg["see"][z].get(hall, 0) > 0.004 and not shut & set(cfg.get("via", {}).get(z, {}).get(hall, [])) for z in zones)
    if base.startswith("day-"): return True
    l = cfg["lamps"][base[5:]]; own = cfg["zone_of"].get(l["room"], "outside")
    if l.get("inside"): return not inner(target) and own in zones      # the light of a fridge is baked with its door open, into its own room
    if l["lumens"] <= 0 or not l.get("radiance") or l.get("unbaked"): return False
    if base[5:] in REACH and target in cfg["probes"]: return own == target or enough(REACH[base[5:]].get(target))
    if base[5:] in REACH: return own in zones or any(enough(REACH[base[5:]].get(z)) for z in zones)
    return any(own == z or cfg["see"][z].get(own, 0) > 0.0015 for z in zones)


DOORS, SHADES = {}, {}
def joined(z, own):
    """Whether a zone gets a good part of its light through another one, with no door between them, like the stairs from the living room."""
    return cfg["see"][z].get(own, 0) > 0.02 and not cfg.get("via", {}).get(z, {}).get(own)
if HOUSE:
    for e in cfg["opens"]:
        if e.get("cover"):
            if e["cover"].get("group"): SHADES[e["cover"]["group"]] = cfg["zone_of"][e["room"]]
            continue
        if e.get("outdoors"): DOORS.setdefault(e.get("door", e["id"]), []).append(e)
    layers += [f"day-{t}+{d}" for t in cfg["times"] for d in DOORS] + [f"day-{t}+{d}" for t in cfg["times"] if not cfg["times"][t].get("stars") for d in SHADES] + cfg.get("spills", []) if not A.only else [x for x in A.only.split(",") if "+" in x]
    layers = [x for x in layers if any(reach(x, n) for n in (*TARGETS, *cfg["probes"]))]; print(len(layers), "layers for", ", ".join(sorted(mine)))
if HOUSE and not A.only and not A.live:                         # light that no longer reaches a room
    for n in (*TARGETS, *cfg["probes"]):
        for f in (*(OUT / "lightmaps" / n).glob("*.rgb16f"), *(OUT / "probes" / n).glob("*.sh32f"), *(OUT / "probes" / f"{n}-open").glob("*.sh32f")):
            if not f.name.startswith("day-") and not (f.name.split(".")[0] in layers and reach(f.name.split(".")[0], n)): f.unlink()
def records():
    """What has been baked: for every light, the build, the samples, and the METHOD of each light map. An interrupted run goes on from here, and rooms that did not change are left alone."""
    f = OUT / "baked.json"; r = json.loads(f.read_text()) if f.exists() else {}
    return {l: {a: v if isinstance(v, list) else [v, m["samples"]] for a, v in m.items() if a != "samples"} for l, m in r.items()}
def want(layer):
    """Samples for a layer. What an open door adds is soft and never seen alone, so half is enough."""
    return A.samples // 2 if "+" in layer else A.samples
def missing(layer):
    """The light maps this light still has to be baked into. A light too weak to keep leaves only its record behind."""
    have = records().get(layer, {}) if A.resume else {}
    return {a for a in (TARGETS if HOUSE else atlas_objs) if reach(layer, a) and not (a in have and have[a][0] == stamp_of(a) and have[a][1] >= want(layer) and have[a][2:] == [WALLS if HOUSE and indoors(a) else method(a)])}
if A.live:
    from bl.live import run; run(globals()); layers = []
if HOUSE and not A.resume and not A.live: (OUT / "baked.json").write_text(json.dumps({l: m if A.only and l not in A.only.split(",") else {a: v for a, v in m.items() if a not in TARGETS} for l, m in records().items()}))      # only the light that is baked now starts over
if HOUSE and NEW:                                               # every room is done with the walls as lamps, see bl/walls.py. What is left below is the yard
    ajar = ""; walls(globals(), {a for a in TARGETS if indoors(a)}, layers); TARGETS = {a for a in TARGETS if not indoors(a)}; probes = {v: q for v, q in probes.items() if not cfg["zones"][v].get("indoor")}; atlas_objs = {a: o for a, o in atlas_objs.items() if a in TARGETS}; layers = [x for x in layers if any(reach(x, n) for n in (*TARGETS, *probes))]
for layer in layers:
    todo = missing(layer); homes = {HOME[a] for a in todo} if HOUSE else set()
    if not todo and (A.resume or not any(reach(layer, v) for v in probes)): print(layer, "is there already"); continue
    base, _, opened = layer.partition("+"); kind, _, name = base.partition("-")
    ajar = cfg["lamps"][name].get("inside", "") if kind == "lamp" else ""
    if door:
        door.rotation_euler.z = math.radians(cfg["door"]["open_deg"]) if opened else 0
    # Sky and bounced sun are separate passes: the sun's direct light is live in the browser.
    steps = [("sky", {"DIRECT", "INDIRECT"}), ("sun", {"INDIRECT"})] if kind == "day" else [("lamp", {"DIRECT", "INDIRECT"})]
    maps, sh = {}, {}
    t0 = time.time()
    for step, passes in steps:
        L.off()
        # Night is a million times dimmer than noon, so bake at a steady level and scale after.
        k = 1 / cfg["times"][name]["scale"] if kind == "day" else 100.0
        {"sky": lambda: L.sky(name, k), "sun": lambda: L.sunlight(name, k), "lamp": lambda: L.lamp(name, k)}[step]()
        scene.cycles.samples = want(layer)
        for atlas, objs in atlas_objs.items():
            if atlas not in todo: continue
            if HOUSE: pose(cfg, lambda e: arrange(e, inner(atlas), opened))
            run_bake(objs, passes, use_clear=True)
            maps.setdefault(atlas, 0); maps[atlas] = maps[atlas] + read(images[atlas]) * [1 / k, 1 / k, 1 / k, 1]
        # Plants work out their own shade, so outdoors they get probes of their own ("-open"), baked without them.
        for vol, (o, fit, n, per) in probes.items():
            if not reach(layer, vol) or HOUSE and A.resume and not any(vol in cfg["chunks"][c]["zones"] for c in homes): continue
            if HOUSE: pose(cfg, lambda e: arrange(e, inner(vol), opened))
            for own, bare in ((vol, False),) if cfg["zones"][vol].get("indoor") else ((vol, False), (f"{vol}-open", True)):
                for q in plants: q.hide_render = bare
                sh.setdefault(own, 0); sh[own] = sh[own] + bake_probes(o, fit, n, per, passes) / k
        for o in plants: o.hide_render = False
    lit = False
    for atlas, m in maps.items():
        if "RAW" in os.environ: (m[..., :3] * math.pi).astype(np.float16).tofile(OUT / "lightmaps" / atlas / f"raw-{layer}.f16")   # RAW=1 keeps the light as traced, to try changes to refill() without a new bake
        rgb = refill(m[..., :3] * math.pi, atlas)
        peak = np.percentile(rgb, 99.9) or 1
        rgb = clear(denoise(rgb / peak, aux[atlas]) * peak, atlas)
        d = OUT / "lightmaps" / atlas; d.mkdir(parents=True, exist_ok=True)
        rgb.astype(np.float16).tofile(d / f"{layer}.rgb16f")
        stamp = d / f"{layer}.stamp"; stamp.unlink(missing_ok=True)
        if not np.isfinite(rgb).all():
            raise SystemExit(f"bad bake: {layer} {atlas}")
        if rgb.max() <= 0 or HOUSE and kind == "lamp" and np.percentile(rgb, 99.9) < 2e-7:             # this light never reaches this atlas
            (d / f"{layer}.rgb16f").unlink(); continue
        lit = True; stamp.write_text(stamp_of(atlas))
        print(f"  {layer:22s} {atlas:9s} mean {rgb.mean():.5f} max {rgb.max():.4f}")
    if not lit and todo and (not HOUSE or kind == "day"):
        raise SystemExit(f"bad bake: {layer} is black everywhere")
    for vol, c in sh.items():
        c = unstick(c, blocked[vol.removesuffix("-open")])
        d = OUT / "probes" / vol; d.mkdir(parents=True, exist_ok=True)
        c.astype(np.float32).tofile(d / f"{layer}.sh32f")
    print(f"{layer} done in {time.time() - t0:.1f}s", flush=True)
    if HOUSE: f = OUT / "baked.json"; old = records(); f.write_text(json.dumps({**old, layer: {**old.get(layer, {}), **{a: [stamp_of(a), want(layer), WALLS if indoors(a) else method(a)] for a in todo}}}))
print(f"all layers {time.time() - total:.0f}s")
