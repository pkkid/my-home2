"""Builds rooms of the real house in Blender: shell, trim, windows, doors, stairs, and the items of the layout.

The shell comes from build/blockout/ (pipeline/blockout.py), so walls and openings are always the measured ones.
Rooms are built from here and rooms/<id>/build.py puts the parts together."""
import json, math, re
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
from bl.common import *
from bl.doors import oval_leaf, panel_door

HOUSE = json.loads((ROOT / "house/house.json").read_text()); LIGHTS = json.loads((ROOT / "house/lights.json").read_text())
LAYOUT = {f.stem: json.loads(f.read_text()) for f in (ROOT / "house/layout").glob("*.json")}
PLAIN = json.loads((ROOT / "build/blockout/blockout.json").read_text()); _points = np.fromfile(ROOT / "build/blockout/shell.bin", "<f4").reshape(-1, 3, 3)
Z = {k: v["z"] for k, v in HOUSE["levels"].items()}; ROOMS = HOUSE["rooms"]; OPENINGS = {o["id"]: o for o in HOUSE["openings"]}
TRIM, FACING = "paint-trim-white", {"front": (0, 1), "back": (0, -1), "left": (1, 0), "right": (-1, 0)}      # which way each wall looks into its room
TURN = {"front": 180, "back": 0, "left": 90, "right": 270}                                                  # and how a thing on it is turned


# ---------------------------------------------------------------- shell

def faces(kind, room):
    a = [_points[m["first"] // 3:(m["first"] + m["count"]) // 3] for m in PLAIN["meshes"] if m["kind"] == kind and m["room"] == room]
    return np.concatenate(a) if a else np.zeros((0, 3, 3), np.float32)


def mesh_of(name, tris, mat, weld=1e-4, **kw):
    """One object from loose triangles, with shared points joined."""
    if not len(tris): return None
    bm = bmesh.new()
    for t in tris: bm.faces.new([bm.verts.new(p) for p in t.tolist()])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=weld); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); o["flat"] = True; return o


def seal(objs):
    """Closes the hairline cracks between large faces. Where a point of one wall lies in the middle of an edge of its neighbor, the browser rounds the two differently and the sky shines
    through in a dotted line. So every edge gets the points that lie on it, and points at the same place become exactly the same."""
    from mathutils.kdtree import KDTree
    objs = [o for o in objs if o.type == "MESH" and o.data.polygons]; near = 2e-4; count = 0
    pts = np.concatenate([np.unique(_points.reshape(-1, 3), axis=0), *[np.array([o.matrix_world @ v.co for v in o.data.vertices], np.float32) for o in objs]])
    tree = KDTree(len(pts)); [tree.insert(p, i) for i, p in enumerate(pts.tolist())]; tree.balance(); first = lambda p: Vector(pts[min(i for _, i, _ in tree.find_range(p, near))].tolist())
    keep = sorted({min(i for _, i, _ in tree.find_range(p, near)) for p in pts.tolist()}); boxes = pts[keep]
    for o in objs:
        me = o.data; m = o.matrix_world; back = m.inverted(); bm = bmesh.new(); bm.from_mesh(me); hit = 0
        for v in bm.verts: v.co = back @ first(m @ v.co)
        for e in list(bm.edges):
            a, b = m @ e.verts[0].co, m @ e.verts[1].co; A, d = np.array(a), np.array(b - a); L = float(np.linalg.norm(d))
            if L < 0.002: continue
            lo, hi = np.minimum(A, A + d) - near, np.maximum(A, A + d) + near; q = boxes[((boxes >= lo) & (boxes <= hi)).all(1)]
            if not len(q): continue
            t = (q - A) @ d / L; far = np.linalg.norm(q - A - np.outer(t / L, d), axis=1); on = (far < near) & (t > 5e-4) & (t < L - 5e-4); q, t = q[on], t[on]; start, edge, done = e.verts[0], e, 0.0
            for i in np.argsort(t):
                edge, v = bmesh.utils.edge_split(edge, start, (t[i] - done) / (L - done)); v.co = back @ Vector(q[i].tolist()); done = t[i]; hit += 1
                edge = next(x for x in v.link_edges if x.other_vert(v) is not start); start = v
        if hit:
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY", ngon_method="EAR_CLIP"); bm.to_mesh(me); me.update()
        elif len(bm.verts): bm.to_mesh(me); me.update()
        bm.free(); count += hit
    print(f"  sealed {count} edges of {len(objs)} walls, floors, and ceilings")


def hexes(text): return re.findall("#[0-9a-fA-F]{6}", str(text))
def paint(color): return "paint-" + color[1:].lower()


FLOOR = {r: f["finishes"]["floor_material"] for r, f in LAYOUT.items() if f.get("finishes", {}).get("floor_material")}      # a material id, named in the layout of the room
FLOOR = {r: m for r, m in FLOOR.items() if (ROOT / "materials" / m / "material.json").exists()}      # a plain color stands in until the material is made


def finish(room):
    """Wall colors by side, ceiling, and floor of a room."""
    f = LAYOUT.get(room, {}).get("finishes", {}); w = f.get("walls", {}); any_ = (hexes(w) or ["#dedad2"])[0]
    return dict(walls={s: paint((hexes(w.get(s)) or [any_])[0]) for s in FACING}, ceiling=paint((hexes(f.get("ceiling")) or ["#efede8"])[0]), floor=FLOOR.get(room) or paint((hexes(f.get("floor")) or ["#8a6a4c"])[-1]))


def side_of(n): return ("front" if n[1] > 0 else "back") if abs(n[1]) >= abs(n[0]) else ("left" if n[0] > 0 else "right")


def shell(room, atlas, parts=("floor", "ceiling", "wall"), keep=lambda c, n: True):
    """The bare room: floor, ceiling, and walls in their colors. keep(center, normal) can leave faces out."""
    f = finish(room); out = []
    for kind in parts:
        t = faces(kind, room)
        if not len(t): continue
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); c = t.mean(1); ok = np.array([keep(a, b) for a, b in zip(c, n)]); t, n = t[ok], n[ok]
        if kind != "wall": out.append(mesh_of(f"{room}-{kind}", t, f[kind], atlas=atlas)); continue
        by = {}
        for i, q in enumerate(n): by.setdefault(f["walls"][side_of(q)], []).append(i)
        out += [mesh_of(f"{room}-wall-{m}", t[i], m, atlas=atlas) for m, i in by.items()]
    return [o for o in out if o]


def reveal(opening, mat, atlas):
    """The inside faces of an opening, painted like the room it belongs to."""
    return [o for k in ("floor", "ceiling", "wall") if (o := mesh_of(f"{opening}-{k}", faces(k, opening), mat if k != "floor" else FLOOR.get(OPENINGS[opening]["rooms"][0], mat), atlas=atlas))]


# ---------------------------------------------------------------- trim

def bars(name, parts, mat, bevel=0.003, **kw): return join(name, [box(name, a, b, mat, bevel=bevel, **kw) for a, b in parts])


def sweep(name, profile, path, mat, closed=False, **kw):
    """Runs a molding profile [(out from the wall, up), ...] along a path of (x, y, z) points, mitered at the corners.
    The wall is on the right hand side of the path, seen from above."""
    n = len(path); P = [Vector(p) for p in path]; bm = bmesh.new(); tag = bm.verts.layers.int.new("tag"); rings = []; rings_at = []
    for i in range(n):
        a = (P[i] - P[i - 1]).normalized() if closed or i else (P[1] - P[0]).normalized(); b = (P[(i + 1) % n] - P[i]).normalized() if closed or i < n - 1 else a
        na, nb = Vector((-a.y, a.x, 0)), Vector((-b.y, b.x, 0)); m = (na + nb).normalized(); m /= max(m.dot(na), 0.3); rings_at.append(m); rings.append([bm.verts.new(P[i] + m * u + Vector((0, 0, v))) for u, v in profile])
    k = len(profile); flat = [p + Vector((0, 0, r)) for p in P for r in run_length(profile)]
    for a, b in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
        for i in range(k - 1): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    bm.verts.index_update(); caps = [] if closed else [bm.faces.new(rings[0]), bm.faces.new(rings[-1][::-1])]
    for v in bm.verts: v[tag] = v.index
    if caps: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.split(bm, geom=caps); bm.faces.index_update()      # the ends get points of their own, because they are not part of the strip
    e0, e1 = profile[0], profile[-1]; full = [*profile, (min(e0[0], e1[0]), max(e0, e1)[1])]; want = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(full, full[1:] + full[:1])) < 0; side = next(f for f in bm.faces if len(f.verts) == 4 and len({v[tag] // k for v in f.verts}) == 2)      # Blender guesses which side is outside, and is wrong for strips around a room
    i, j = sorted({v[tag] % k for v in side.verts}); side.normal_update(); q = Vector((rings_at[side.verts[0][tag] // k])); (u0, v0), (u1, v1) = profile[i], profile[j]; out = q * (v1 - v0) + Vector((0, 0, u0 - u1)); out *= -1 if want else 1
    if side.normal.dot(out) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    flat = [flat[v[tag]] if any(len(f.verts) == 4 and len({q[tag] // k for q in f.verts}) == 2 for f in v.link_faces) else None for v in bm.verts]
    bm.verts.layers.int.remove(tag)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); unroll(me, flat); o = add(name, me, mat, **kw); harden(o, 40); return o


def split(tris, cuts):
    """Cuts loose triangles along planes [(axis, value), ...], so that every piece lies on one side of each."""
    if not len(tris): return tris
    bm = bmesh.new()
    for t in tris: bm.faces.new([bm.verts.new(p) for p in t.tolist()])
    for axis, v in cuts:
        co, no = Vector(), Vector(); co[axis] = v; no[axis] = 1
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); out = np.array([[tuple(v.co) for v in f.verts] for f in bm.faces], np.float32).reshape(-1, 3, 3); bm.free()
    n = np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]); return out[np.linalg.norm(n, axis=1) > 1e-9]


def painted(room, atlas, cuts, look, kinds=("wall",), shift={}):
    """The walls of a room in several finishes. look(center, normal) names the material of each piece after cutting, None: the usual color.
    shift: {material: (u, v)} moves a tile pattern by meters along the wall and up, so that its joints lie where the real ones do."""
    f = finish(room); by = {}; out = []
    for kind in kinds:
        t = split(faces(kind, room), cuts)
        if not len(t): continue
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)
        for i, (c, q) in enumerate(zip(t.mean(1), n)): by.setdefault(look(c, q) or (f["walls"][side_of(q)] if kind == "wall" else f[kind]), []).append(t[i])
    for m, t in by.items():
        o = mesh_of(f"{room}-wall-{m}", np.array(t), m, atlas=atlas); out.append(o)
        if m in shift: world_uv(o); size = material_spec(m).get("size_m", [1, 1]); [setattr(d, "uv", (d.uv[0] - shift[m][0] / size[0], d.uv[1] - shift[m][1] / size[1])) for d in o.data.uv_layers["UVMap"].data]
    return out


def moulding(name, room, atlas, prof, z=0.0, gaps=(), skip=(), mat=TRIM, side=0.065, only=None):
    """A strip along every wall of the floor plan at one height, open where doors, windows, and passages are, with mitered corners.
    gaps: extra (x0, y0, x1, y1) boxes to leave open. skip: numbers of walls without it, only: the walls that have it. side: how wide the trim beside doors is."""
    s = ROOMS[room]; base = Z[s["level"]] + z; plan = s["floor"]; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(plan, plan[1:] + plan[:1])); plan = plan if area > 0 else plan[::-1]
    low, high = z + min(v for _, v in prof), z + max(v for _, v in prof); runs = []; made = []
    for i, (a, b) in enumerate(zip(plan, plan[1:] + plan[:1])):
        if i in skip or only is not None and i not in only: continue
        a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; cuts = []
        for o in OPENINGS.values():
            if room not in o["rooms"] or o["bottom"] > high - 0.045 or o["top"] < low: continue
            c = Vector(o["center"]) - a; off = abs(c.x * d.y - c.y * d.x)
            if off < 0.2: k = side if "door" in o["kind"] else side + 0.015 if o["kind"] == "window" else 0; cuts.append((c.dot(d) - o["width"] / 2 - k, c.dot(d) + o["width"] / 2 + k))
        for x0, y0, x1, y1 in gaps:
            q = [(Vector(p) - a) for p in ((x0, y0), (x1, y1))]
            if all(abs(v.x * d.y - v.y * d.x) < 0.15 for v in q): t = sorted(v.dot(d) for v in q); cuts.append(tuple(t))
        at = 0.0
        for c0, c1 in sorted(cuts):
            if c0 > at + 0.02: runs.append((a + d * at, a + d * min(c0, L)))
            at = max(at, c1)
        if at < L - 0.02: runs.append((a + d * at, b))
    chains = []
    for p, q in runs:                                             # pieces that meet in a corner become one strip
        if chains and (chains[-1][-1] - p).length < 1e-4: chains[-1].append(q)
        else: chains.append([p, q])
    if len(chains) > 1 and (chains[-1][-1] - chains[0][0]).length < 1e-4: chains[0] = chains.pop() + chains[0][1:]
    for c in chains:
        ring = len(c) > 3 and (c[0] - c[-1]).length < 1e-4; made.append(sweep(f"{name}-{len(made)}", prof, [(p.x, p.y, base) for p in (c[:-1] if ring else c)], mat, closed=ring, atlas=atlas))
    return join(name, made) if made else None


def baseboards(room, atlas, height, gaps=(), thick=0.014, skip=()):
    """Along every wall of the floor plan, open where doors and passages are."""
    return moulding(f"{room}-baseboard", room, atlas, [(0, 0), (thick, 0), (thick, height - 0.016), (thick * 0.75, height - 0.008), (thick * 0.4, height - 0.003), (0, height)], gaps=gaps, skip=skip)


COLONIAL = [(0, 0), (0.017, 0), (0.017, 0.010), (0.013, 0.016), (0.015, 0.024), (0.015, 0.034), (0.008, 0.052), (0.007, 0.062), (0, 0.065)]      # out from the wall, away from the door


def casing(name, o, room, atlas, width=0.065):
    """Molding around a door on the side of one room, mitered at the top."""
    wall = o["wall"] if o["rooms"][0] == room else {"front": "back", "back": "front", "left": "right", "right": "left"}.get(o["wall"], o["wall"]); turn = math.radians(o["angle"]) if "angle" in o else None
    # n points into the room. "wall" names the side of the first room the opening is on, but some are named from the other side, so ask the plan.
    d = Vector((math.cos(turn), math.sin(turn))) if turn is not None else (Vector((1, 0)) if o["wall"] in ("front", "back") else Vector((0, 1))); n = Vector((-d.y, d.x)); c = Vector(o["center"])
    if not inside(ROOMS[room]["floor"], c + n * (o["depth"] / 2 + 0.05)): n = -n
    base = c + n * (o["depth"] / 2); z = Z[o["level"]]; w = o["width"] / 2; h = o["top"]; k = width / 0.065; rings = []; bm = bmesh.new()
    for (u, v), (su, sv) in (((-w, 0), (-1, 0)), ((-w, h), (-1, 1)), ((w, h), (1, 1)), ((w, 0), (1, 0))):
        rings.append([bm.verts.new((*(base + d * (u + su * a * k) + n * out), z + v + sv * a * k)) for out, a in COLONIAL])
    for a, b in zip(rings, rings[1:]):
        for i in range(len(COLONIAL) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    flat = [Vector((*(base + d * (u + su * r * k)), z + v + sv * r * k)) for (u, v), (su, sv) in (((-w, 0), (-1, 0)), ((-w, h), (-1, 1)), ((w, h), (1, 1)), ((w, 0), (1, 0))) for r in run_length(COLONIAL)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); f = max(bm.faces, key=lambda f: f.calc_center_median().dot(Vector((*n, 0))))
    if f.normal.dot(Vector((*n, 0))) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); unroll(me, flat); q = add(name, me, TRIM, atlas=atlas); harden(q, 40); return q


def inside(poly, p):
    x, y = p[0], p[1]; hit = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: hit = not hit
    return hit


# ---------------------------------------------------------------- windows

def sliding_window(o, atlas, grid=(3, 2), out_atlas=None):
    """A white vinyl slider in a back or front wall: frame, two sashes that pass each other, bars between the panes."""
    x0, x1 = o["center"][0] - o["width"] / 2, o["center"][0] + o["width"] / 2; z = Z[o["level"]]; z0, z1 = z + o["bottom"], z + o["top"]; yc = o["center"][1]; s = 1 if o["wall"] == "back" else -1      # s: toward outdoors
    V, half = "vinyl-white", o["depth"] / 2; Y = lambda a, b: tuple(sorted((yc + s * a, yc + s * b))); parts = []
    def bar(xa, xb, ya, yb, za, zb): y = Y(ya, yb); parts.append(((xa, y[0], za), (xb, y[1], zb)))
    f = 0.034                                                     # the frame, in two halves so light maps never mix indoors with outdoors
    for ya, yb in ((-0.012, 0.030), (0.030, half + 0.012)):
        bar(x0, x0 + f, ya, yb, z0, z1); bar(x1 - f, x1, ya, yb, z0, z1); bar(x0 + f, x1 - f, ya, yb, z1 - f, z1); bar(x0 + f, x1 - f, ya, yb, z0, z0 + f)
    for ya in (-0.012, 0.028): bar(x0 + f, x1 - f, ya, ya + 0.005, z0 + f, z0 + f + 0.010)      # rails the sashes run on
    mid, r = (x0 + x1) / 2, 0.040; glass = []
    for k, (a, b, y) in enumerate(((x0 + f, mid + r / 2, 0.000), (mid - r / 2, x1 - f, 0.036))):      # the left one is on the inside
        za, zb = z0 + f + 0.004, z1 - f; bar(a, a + r, y, y + 0.030, za, zb); bar(b - r, b, y, y + 0.030, za, zb); bar(a + r, b - r, y, y + 0.030, za, za + r); bar(a + r, b - r, y, y + 0.030, zb - r, zb)
        gx0, gx1, gz0, gz1 = a + r, b - r, za + r, zb - r
        for i in range(1, grid[0]): c = gx0 + (gx1 - gx0) * i / grid[0]; bar(c - 0.009, c + 0.009, y + 0.012, y + 0.020, gz0, gz1)
        for i in range(1, grid[1]): c = gz0 + (gz1 - gz0) * i / grid[1]; bar(gx0, gx1, y + 0.0125, y + 0.0195, c - 0.009, c + 0.009)
        g = [(gx0, gz0), (gx1, gz0), (gx1, gz1), (gx0, gz1)]; yy = yc + s * (y + 0.004); me = bpy.data.meshes.new(f"{o['id']}-pane-{k}"); me.from_pydata([(px, yy, pz) for px, pz in (g if s < 0 else g)], [], [(0, 1, 2, 3)]); p = add(me.name, me, "glass-clear", role="glass"); p.visible_shadow = False; glass.append(p)
    w = bars(f"{o['id']}-frame", parts, V, bevel=0.0025, atlas=atlas)
    lock = box(f"{o['id']}-lock", (mid - 0.02, *Y(-0.012, 0.0)[:1], (z0 + z1) / 2 - 0.035), (mid + 0.004, Y(-0.012, 0.002)[1], (z0 + z1) / 2 + 0.035), V, bevel=0.003, atlas=atlas)
    return [join(w.name, [w, lock]), *glass]


def window_trim(name, openings, room, atlas, width=0.08, stool=0.05):
    """Flat casing around one or more windows in one wall, with one shared sill board and apron."""
    o = openings[0]; s = -1 if o["wall"] == "back" else 1; y = o["center"][1] + s * o["depth"] / 2; z = Z[o["level"]]; t = 0.018; parts = []; bottom = z + min(q["bottom"] for q in openings); xs = []
    Y = lambda a, b: tuple(sorted((y + s * a, y + s * b)))
    for q in openings:
        x0, x1, z1 = q["center"][0] - q["width"] / 2, q["center"][0] + q["width"] / 2, z + q["top"]; a, b = Y(0, t); xs += [x0, x1]
        parts += [((x0 - width, a, bottom), (x0, b, z1)), ((x1, a, bottom), (x1 + width, b, z1)), ((x0 - width, a, z1), (x1 + width, b, z1 + width))]
    a, b = Y(-0.075, stool); parts.append(((min(xs) - width - 0.03, a if s < 0 else y, bottom - 0.026), (max(xs) + width + 0.03, y if s < 0 else b, bottom)))
    a, b = Y(0, 0.016); parts.append(((min(xs) - width, a, bottom - 0.026 - 0.065), (max(xs) + width, b, bottom - 0.026)))
    return bars(name, parts, TRIM, bevel=0.004, atlas=atlas)


# ---------------------------------------------------------------- assets

def bring(asset):
    """Loads the objects of build/assets/<id>/asset.blend. Materials come from the shared library."""
    f = ROOT / "build/assets" / asset / "asset.blend"
    if not f.exists(): return None
    with bpy.data.libraries.load(str(f), link=False) as (src, dst): dst.objects = list(src.objects)
    old = set()
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
        for s in (o.material_slots if o.type == "MESH" else ()): old.add(s.material); s.material = material(s.material.name.split(".")[0])
    for m in old:
        if m and m.users == 0: bpy.data.materials.remove(m)
    return list(dst.objects)


SPECS = {}
def spec_of(asset):
    if asset not in SPECS: f = ROOT / "assets" / asset / "asset.json"; SPECS[asset] = json.loads(f.read_text()) if f.exists() else None
    return SPECS[asset]


MISSING = []
FLAT = ("outlet-", "switch-plate-", "wall-thermostat-", "thermostat-", "wall-climate-control-", "doorbell-button-", "opener-wall-button-")      # small, flat, and on a wall


class Placed:
    """One item of the layout, standing in the room. "tilt" leans it back further, in degrees, like a pillow against a sloping back, and "roll" leans it sideways."""
    def __init__(self, item, room, atlas, zone, still=False):
        """still: nothing in it can be moved here, so drawer fronts and the like get baked light as well. Or a function that says so for one moving part."""
        self.id, self.asset, self.room = item["id"], item["asset"], room; self.spec = dict(spec_of(self.asset) or {}); every = self.spec.get("moving", [])
        frozen = {m["object"] for m in every if still is True or callable(still) and still(m)}; self.spec["moving"] = [m for m in every if m["object"] not in frozen]
        self.matrix = Matrix.Translation(item["position"]) @ Matrix.Rotation(math.radians(item.get("rotation", 0)), 4, "Z") @ Matrix.Rotation(-math.radians(item.get("tilt", 0)), 4, "X") @ Matrix.Rotation(math.radians(item.get("roll", 0)), 4, "Y"); obs = bring(self.asset)
        if obs is None: MISSING.append(self.asset); obs = stand_in(item)
        self.objects = {}
        for o in obs:
            name = part = re.sub(r"\.\d{3}$", "", o.name); n = 1
            while name in self.objects: n += 1; name = f"{part}-{n}"      # two parts with the same name, like the balls of a curtain rod
            self.objects[name] = o; o["part"] = part
        for name, o in self.objects.items():
            if o.parent is None: o.matrix_world = self.matrix @ o.matrix_basis      # matrix_world is not worked out yet for objects just loaded
            o.name = f"{self.id}/{name}"; o["item"] = self.id; o["zone"] = zone
            if o.type == "MESH" and o.data.materials and all(m and material_spec(m.name.split(".")[0]).get("kind") == "glass" for m in o.data.materials) and o.get("role") != "light": o["role"] = "glass"; o.pop("atlas", None)
            if o.type == "MESH":
                o.data = o.data.copy() if o.data.users > 1 and o.get("role") == "shell" else o.data
                if (still is True or name in frozen) and o.get("role") == "dynamic" and max(o.dimensions) > 0.25: o["role"] = "shell"; o.data = o.data.copy() if o.data.users > 1 else o.data
                if o.get("role") == "shell": o["atlas"] = atlas
                if name in ("display", "temperature"): o["live"] = True
                if not item.get("solid", True): o["soft"] = True
        # Chairs at tables slide out before somebody sits, so probes light them. The blockout works out how far and which way there is room.
        pull = next((i["pull"] for i in PLAIN["items"] if i["id"] == self.id and i.get("pull")), None); self.pull = [round(v, 3) for v in pull[:2]] if pull and self.spec.get("seats") else None
        if self.pull and "slide" in item: k = item["slide"] / math.hypot(*self.pull); self.pull = [round(v * k, 3) for v in self.pull]
        self.slide = round(math.hypot(*self.pull), 3) if self.pull else 0
        moving = {m["object"] for m in self.spec.get("moving", [])} | (set(self.objects) if self.slide else set())
        for name in moving & set(self.objects):
            o = self.objects[name]; o["moves"] = True
            if o.get("role") == "shell": o["role"] = "dynamic"; del o["atlas"]
        # What a visitor can take or push must not leave its shadow in the light maps. It brings one along instead, see contacts.py.
        # Outlets and switches are thinner than a texel of a light map is wide, so baked they only leave a dirty rim on the wall. They do the same.
        self.loose = bool(item.get("loose", self.spec.get("loose"))); self.flat = self.asset.startswith(FLAT)
        if self.loose or self.slide or self.flat:
            for o in self.objects.values():
                o["unbaked"] = True
                if o.get("role") == "shell": o["role"] = "dynamic"; o.pop("atlas", None)

    def point(self, p): return [round(v, 4) for v in self.matrix @ Vector(p)]
    def way(self, p): return [round(v, 4) for v in self.matrix.to_3x3() @ Vector(p)]


def stand_in(item):
    """Gray boxes of the blockout, while an asset is not finished."""
    b = next((i for i in PLAIN["items"] if i["id"] == item["id"]), None); parts = b["parts"] if b else [[0, 0, 0, *item.get("size", [0.2, 0.2, 0.2]), ""]]
    return [bars("stand-in", [((x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + h)) for x, y, z, w, d, h, *_ in parts], "test-gray", bevel=0.004)]


# ---------------------------------------------------------------- finish

def tidy(keep=()):
    """Joins everything that never moves and that nobody can use, so the browser draws few objects.
    Every point remembers which piece it came from (_PIECE, counted from 1, names in "pieces"), so that furniture can still be moved: bl/live.py, and squeeze.mjs, which keeps it out of what visitors load."""
    groups = {}
    for o in list(bpy.data.objects):
        if o.type != "MESH" or o.get("moves") or o.get("use") or o.get("lamp") or o.get("live") or o.name in keep or o.parent or o.children or o.get("both") and o.get("role") == "dynamic": continue
        if o.get("role") in ("shell", "dynamic"): groups.setdefault((o["role"], o.get("atlas", ""), o.get("zone", ""), bool(o.get("soft")), o.get("within", ""), "_SWAY" in o.data.attributes, bool(o.get("unbaked"))), []).append(o)
    for (role, atlas, zone, soft, box, sway, loose), obs in groups.items():
        if len(obs) < 2: continue
        names = {}
        for o in obs:
            if o.data.users > 1: o.data = o.data.copy()
            o.data.transform(o.matrix_world); o.matrix_world = Matrix(); a = o.data.attributes.new("_PIECE", "FLOAT", "POINT"); a.data.foreach_set("value", [names.setdefault(o.name.split("/")[0], len(names) + 1)] * len(o.data.vertices))
            for u in list(o.data.uv_layers)[1:]:
                if u.name != "Lightmap": o.data.uv_layers.remove(u)
            for a in [a.name for a in o.data.color_attributes]: o.data.color_attributes.remove(o.data.color_attributes[a])
        j = join(f"{atlas or zone}-{role}{'-loose' if loose else ''}{'-soft' if soft else ''}{'-sway' if sway else ''}{'-in-' + box if box else ''}", obs)
        for k in [k for k in j.keys() if k in ("item", "part", "use")]: del j[k]
        j["pieces"] = " ".join(names)


def check_uv():
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.uv_layers: world_uv(o)
        if o.type == "MESH": o.data.uv_layers[0].name = "UVMap"
