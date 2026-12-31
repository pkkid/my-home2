"""Parts shared by the things in the garage: bent pipes, rods, turned parts, cut plates, folded sheet metal, screws, casters, wood that runs along its board."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from bl.common import add, box, cut, harden, join, lathe, material_spec, smooth, tube, world_uv

V = Vector


def bake(o):
    """Puts an object's place and turn into its points and gives it texture coordinates."""
    o.data.transform(o.matrix_basis); o.matrix_basis = Matrix(); o.data.update()
    if not o.data.uv_layers: world_uv(o)
    o.data.uv_layers[0].name = "UVMap"; return o


def fuse(name, parts, role=None):
    o = join(name, [bake(p) for p in flat(parts)]); o.data.name = name
    if role: o["role"] = role
    return o


def flat(parts):
    out = []
    for p in parts: out += flat(p) if isinstance(p, (list, tuple)) else [p]
    return out


def mesh(name, verts, faces, mat, angle=35, fix=True, sharp=True, **kw):
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in verts]
    for f in faces: bm.faces.new([vs[i] for i in f])
    if fix: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); (harden if sharp else smooth)(o, angle); return o


def moved(o, at=(0, 0, 0), to=None, up=None):
    """Turns a part made along +Z so that it points along `to`, then moves it."""
    m = V(to).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() if to is not None else Matrix(); m.translation = V(at); o.data.transform(m); o.data.update(); return o


def turned(profile, at, to, mat, segments=24, angle=35, **kw):
    """Spins (radius, along) points around an axis that starts at `at` and points along `to`."""
    o = lathe("t", profile, mat, segments=segments, **kw); world_uv(o); smooth(o, angle); return moved(o, at, to)


def rod(a, b, r, mat, segments=12, soft=0.0, **kw):
    a, b = V(a), V(b); L = (b - a).length; s = soft or min(r * 0.18, 0.0012)
    return turned([(0, 0), (r - s, 0), (r, s), (r, L - s), (r - s, L), (0, L)], a, b - a, mat, segments, **kw)


def rounded(points, bend, steps=5, closed=False):
    """Replaces every corner of a line through points by an arc-like curve that starts `bend` before it."""
    P = [V(p) for p in points]; out = [] if closed else [P[0]]; n = len(P)
    for k in range(n) if closed else range(1, n - 1):
        a, b, c = P[k - 1], P[k], P[(k + 1) % n]; u, v = a - b, c - b; q = min(bend, u.length * 0.49, v.length * 0.49); p0, p2 = b + u.normalized() * q, b + v.normalized() * q
        out += [p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p2 * t * t for t in (j / steps for j in range(steps + 1))]
    return out if closed else out + [P[-1]]


def pipe(points, r, mat, bend=0.03, segments=12, steps=5, closed=False, caps=True, squash=None, **kw):
    """A pipe or wire with straight runs and round bends. r: radius, or a list with one radius per point (then without bends).
    squash: (width, height) factors for flat bars."""
    many = isinstance(r, (list, tuple)); L = [V(p) for p in points] if many or bend <= 0 else rounded(points, bend, steps, closed); n = len(L); R = list(r) if many else [r] * n; bm = bmesh.new(); rings = []
    tang = lambda k: ((L[(k + 1) % n] - L[k - 1]) if closed else (L[min(k + 1, n - 1)] - L[max(k - 1, 0)])).normalized()
    t = tang(0); x = t.orthogonal().normalized() if squash is None else (V((0, 0, 1)).cross(t).normalized() if abs(t.z) < 0.95 else V((1, 0, 0)).cross(t).normalized()); uv = []; run = 0.0
    sw, sh = squash or (1, 1); frames = []
    for k in range(n):
        q = tang(k); x = (x - q * x.dot(q)).normalized(); y = q.cross(x); frames.append((L[k], x.copy(), y)); run += (L[k] - L[k - 1]).length if k else 0; uv.append(run)
        rings.append([bm.verts.new(L[k] + (x * math.cos(a) * sw + y * math.sin(a) * sh) * R[k]) for a in (i * 2 * math.pi / segments for i in range(segments))])
    lay = bm.loops.layers.uv.new("UVMap"); mid = mat if isinstance(mat, str) else mat[0]; su, sv = material_spec(mid).get("size_m", [1, 1])
    for k in range(n if closed else n - 1):
        a, b = rings[k], rings[(k + 1) % n]; shift = 0
        if closed and k == n - 1: shift = min(range(segments), key=lambda s: (a[0].co - b[s].co).length)
        u0, u1 = uv[k], uv[k + 1] if k + 1 < n else run + (L[0] - L[-1]).length
        for i in range(segments):
            j = i + 1; f = bm.faces.new((a[i], a[j % segments], b[(j + shift) % segments], b[(i + shift) % segments])); c = 2 * math.pi * R[k]
            for l, w in zip(f.loops, ((u0, i), (u0, j), (u1, j), (u1, i))): l[lay].uv = (w[0] / su, w[1] / segments * c / sv)
    if caps and not closed:
        for ring in (rings[0][::-1], rings[-1]):
            f = bm.faces.new(ring)
            for l in f.loops: l[lay].uv = (l.vert.co.x / su, l.vert.co.z / sv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("pipe"); bm.to_mesh(me); bm.free(); o = add("pipe", me, mat, **kw); smooth(o, 50); return o


def plate(points, depth, mat, bevel=0.0008, plane="xz", at=0.0, segments=2, holes=(), angle=40, **kw):
    """A flat shape cut from sheet, `depth` thick, with rounded edges. plane xz: points are (x, z), front at y=at, thickness toward +y.
    plane xy: (x, y), underside at z=at. plane yz: (y, z), from x=at toward +x. holes: more outlines cut out of it."""
    put = {"xz": lambda u, v, w: (u, at + w, v), "xy": lambda u, v, w: (u, v, at + w), "yz": lambda u, v, w: (at + w, u, v)}[plane]; bm = bmesh.new(); loops = [list(points)] + [list(h) for h in holes]
    tri = tessellate_polygon([[V((u, v, 0)) for u, v in l] for l in loops]); all_ = [p for l in loops for p in l]; F = [bm.verts.new(put(u, v, 0)) for u, v in all_]; B = [bm.verts.new(put(u, v, depth)) for u, v in all_]; k = 0
    if not holes: bm.faces.new(F); bm.faces.new(B[::-1])
    else:
        for t in tri:
            if len({all_[i] for i in t}) == 3: bm.faces.new([F[i] for i in t]); bm.faces.new([B[i] for i in t][::-1])
    rim = []
    for l in loops:
        n = len(l)
        for i in range(n): j = (i + 1) % n; bm.faces.new((F[k + i], B[k + i], B[k + j], F[k + j])); rim += [(F[k + i], F[k + j]), (B[k + i], B[k + j])]
        k += n
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel: bmesh.ops.bevel(bm, geom=[bm.edges.get(e) for e in rim], offset=min(bevel, depth * 0.45), segments=segments, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new("plate"); bm.to_mesh(me); bm.free(); o = add("plate", me, mat, **kw); harden(o, angle); return o


def bore(o, cutters):
    """Cuts closed shapes out of a part."""
    for c in cutters:
        bake(c); m = o.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = c; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(c)
    return o


def rrect(x0, y0, x1, y1, r=0.01, n=5):
    """Outline of a rectangle with round corners, counterclockwise. r: one radius, or four from the lower left on."""
    R = r if isinstance(r, (list, tuple)) else [r] * 4; out = []
    for (cx, cy, a), q in zip(((x0, y0, 180), (x1, y0, 270), (x1, y1, 0), (x0, y1, 90)), R):
        if q < 1e-5: out.append((cx, cy)); continue
        mx, my = cx + (q if cx == x0 else -q), cy + (q if cy == y0 else -q); out += [(mx + q * math.cos(math.radians(a + 90 * i / n)), my + q * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return out


def circle(cx, cy, r, n=24, start=0.0): return [(cx + r * math.cos(start + 2 * math.pi * i / n), cy + r * math.sin(start + 2 * math.pi * i / n)) for i in range(n)]


def loft(sections, mat, angle=40, caps=(True, True), closed=True, **kw):
    """A skin over cross-sections that all have the same number of points."""
    v, f, n = [], [], len(sections[0])
    for s in sections: v += [tuple(p) for p in s]
    for k in range(len(sections) - 1):
        for i in range(n if closed else n - 1): j = (i + 1) % n; f.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    if caps[0]: f.append(tuple(range(n))[::-1])
    if caps[1]: f.append(tuple(range((len(sections) - 1) * n, len(sections) * n)))
    return mesh("loft", v, f, mat, angle, **kw)


def smoother(o, levels=1, angle=60):
    """Rounds a coarse shape by subdivision."""
    m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = levels; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; smooth(o, angle); return o


def board(lo, hi, mat, along="x", shift=(0, 0), bevel=0.0025, **kw):
    """A piece of wood whose grain runs along it on every side. shift: moves the picture, so that boards differ."""
    o = box("board", lo, hi, mat, bevel=bevel, **kw); return grain(o, along, shift)


def grain(o, along="x", shift=(0, 0)):
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); a = "xyz".index(along); rest = [i for i in range(3) if i != a]; spec = [material_spec(m.name) for m in me.materials]
    for p in me.polygons:
        su, sv = spec[p.material_index].get("size_m", [1, 1]); n = [abs(c) for c in p.normal]
        for l in p.loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co
            if n[a] > max(n[i] for i in rest): u, v = c[rest[0]], c[rest[1]]
            else: w = rest[0] if n[rest[1]] >= n[rest[0]] else rest[1]; u, v = c[a], c[w] + (0.0 if w == rest[0] else 0.37 * sv)
            uv.data[l].uv = (u / su + shift[0], v / sv + shift[1])
    return o


def lengthwise(o, along="x"):
    """Like grain(), for metal whose drawn lines run along v."""
    grain(o, along); uv = o.data.uv_layers["UVMap"].data
    for l in uv: l.uv = (l.uv[1], l.uv[0])
    return o


def screw(at, to, r=0.004, mat="steel-galvanized", segments=14, slot=True, **kw):
    """A pan-head screw with a cross recess, lying on a surface that faces `to`."""
    kw.setdefault("role", "dynamic"); h = r * 0.55; parts = [turned([(r, 0), (r * 0.98, h * 0.35), (r * 0.75, h * 0.8), (r * 0.34, h), (r * 0.22, h * 0.35), (0, h * 0.35)] if slot else [(r, 0), (r * 0.98, h * 0.35), (r * 0.7, h * 0.85), (0, h)], at, to, mat, segments, 50, **kw)]; return parts[0]


def hexbolt(at, to, r=0.007, h=0.005, mat="steel-galvanized", washer=True, **kw):
    kw.setdefault("role", "dynamic"); parts = []
    if washer: parts.append(turned([(r * 1.7, 0), (r * 1.7, 0.0010), (r * 1.6, 0.0014), (0, 0.0014)], at, to, mat, 18, **kw))
    o = turned([(r, 0.001), (r, h * 0.82), (r * 0.84, h), (0, h)], at, to, mat, 6, 20, **kw); parts.append(o); return parts


def finish_all(role_small="dynamic"):
    """Every object gets texture coordinates and its place baked in, unless it has a pivot."""
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.data.uv_layers: world_uv(o)


def hinge_at(o, at):
    """Moves an object's origin to `at` without moving the object."""
    bake(o); o.data.transform(Matrix.Translation(-V(at))); o.location = V(at); return o


def caster(x, y, r=0.05, w=0.024, height=None, turn=0.0, brake=False, plate_mat="steel-galvanized", wheel="plastic-black-satin", tire="rubber-black"):
    """A swivel or fixed caster that stands on z = 0. height: up to the underside of what it carries."""
    H = height or r * 2 + 0.022; p = []; kw = dict(role="dynamic")
    p.append(turned([(0, -w / 2), (r * 0.30, -w / 2 - 0.002), (r * 0.36, -w / 2), (r * 0.66, -w / 2 + 0.004), (r * 0.74, -w / 2), (r * 0.80, -w / 2), (r * 0.80, w / 2), (r * 0.74, w / 2), (r * 0.66, w / 2 - 0.004), (r * 0.36, w / 2), (r * 0.30, w / 2 + 0.002), (0, w / 2)], (0, 0, r), (1, 0, 0), wheel, 24, **kw))
    p.append(turned([(r * 0.78, -w / 2), (r * 0.93, -w / 2), (r, -w / 2 + 0.005), (r, w / 2 - 0.005), (r * 0.93, w / 2), (r * 0.78, w / 2)], (0, 0, r), (1, 0, 0), tire, 28, **kw))
    for s in (-1, 1):
        x0 = s * (w / 2 + 0.004); q = plate([(-r * 0.22, r * 0.86), (r * 0.16, r * 0.80), (r * 0.42, r * 1.3), (r * 0.72, H - 0.008), (-r * 0.05, H - 0.008)], 0.0022, plate_mat, 0.0005, "yz", x0 - (0.0022 if s < 0 else 0), **kw); p.append(q)
    p.append(box("c", (-w / 2 - 0.0062, -r * 0.05, H - 0.0102), (w / 2 + 0.0062, r * 0.72, H - 0.0080), plate_mat, bevel=0.0006, **kw)); p.append(rod((-w / 2 - 0.010, 0, r), (w / 2 + 0.010, 0, r), 0.0045, plate_mat, 10, **kw)); p.append(box("c", (-0.030, r * 0.34 - 0.034, H - 0.0030), (0.030, r * 0.34 + 0.034, H), plate_mat, bevel=0.0006, **kw)); p.append(turned([(0.017, 0), (0.017, 0.005), (0, 0.005)], (0, r * 0.34, H - 0.0082), (0, 0, 1), plate_mat, 16, **kw))
    if brake: p.append(box("c", (-w / 2 - 0.004, -r * 0.95, r * 1.42), (w / 2 + 0.004, -r * 0.1, r * 1.42 + 0.006), "plastic-black-satin", bevel=0.002, **kw))
    o = fuse("caster", p); o.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z")); o.data.transform(Matrix.Translation((x, y, 0))); return o


# ---------------------------------------------------------------- black steel cabinets and drawers

BLACK, ALU = "enamel-black-cabinet", "metal-aluminum-extruded"


def soften(points, r=0.002, n=2, closed=True):
    """Rounds the corners of a flat outline."""
    out = []; k = len(points)
    for i, p in enumerate(points):
        if not closed and i in (0, k - 1): out.append(p); continue
        a, b, c = V(points[i - 1]), V(p), V(points[(i + 1) % k]); u, v = a - b, c - b; q = min(r, u.length * 0.45, v.length * 0.45); p0, p2 = b + u.normalized() * q, b + v.normalized() * q; out += [tuple(p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p2 * t * t) for t in (j / n for j in range(n + 1))]
    return out


def lock(at, to=(0, -1, 0), r=0.0095):
    """A small chrome cylinder lock with its key slot."""
    a = V(at); return [turned([(r * 1.2, 0), (r * 1.2, 0.0010), (r, 0.0022), (r * 0.80, 0.0022), (r * 0.78, 0.0014), (0, 0.0014)], a, to, "metal-chrome-polished", 24, role="dynamic"), box("slot", a + V((-0.0006, -0.0018, -0.0034)), a + V((0.0006, -0.0012, 0.0034)), "metal-black", bevel=0, role="dynamic")]


def steel_door(x0, x1, z0, z1, yb, s, name="door"):
    """A door of a black garage cabinet with its hinge on the outside. yb: front of the body. s: -1 left door, 1 right door.
    The panel slants back at the hinge; an aluminum strip covers the edge where the two doors meet."""
    w = x1 - x0; p = [(0, yb - 0.002), (0, yb - 0.006), (0.036, yb - 0.022), (w - 0.046, yb - 0.022), (w - 0.040, yb - 0.008), (w, yb - 0.008), (w, yb - 0.002)]; put = (lambda u: x0 + u) if s < 0 else (lambda u: x1 - u)
    d = plate(soften([(put(u), y) for u, y in p], 0.0028, 3), z1 - z0, BLACK, 0.0012, "xy", z0); a, b = w - 0.0335, w - 0.0012
    rib = [(a, yb - 0.0075), (a, yb - 0.020), (a + 0.0025, yb - 0.0265), (a + 0.0085, yb - 0.0295), (a + 0.0135, yb - 0.0280), (a + 0.0150, yb - 0.0262), (a + 0.0165, yb - 0.0280), (a + 0.0215, yb - 0.0295), (b - 0.0030, yb - 0.0280), (b, yb - 0.0230), (b, yb - 0.0075)]
    strip = plate(soften([(put(u), y) for u, y in rib], 0.0022, 3), z1 - z0 + 0.0004, ALU, 0.0006, "xy", z0 - 0.0002, angle=50); e = x0 if s < 0 else x1; h = z1 - z0; parts = [d, strip]
    for z in (z0 + h * 0.14, z1 - h * 0.14):
        for k in range(3): parts.append(rod((e + s * 0.0012, yb - 0.0025, z - 0.0375 + k * 0.0252), (e + s * 0.0012, yb - 0.0025, z - 0.0375 + k * 0.0252 + 0.0246), 0.0030, BLACK, 10))
    return parts


def drawer(x0, x1, z0, z1, y, silver=True, pull=0.030):
    """A drawer front with a full-width finger pull along its top edge. y: the front of the cabinet body."""
    parts = [box("front", (x0, y - 0.0150, z0), (x1, y - 0.001, z1 - pull * 0.55), BLACK, bevel=0.0022)]; t = z1
    sec = [(y - 0.001, t - pull), (y - 0.0165, t - pull), (y - 0.0180, t - pull + 0.004), (y - 0.0280, t - pull + 0.0075), (y - 0.0315, t - pull + 0.0125), (y - 0.0300, t - pull + 0.0190), (y - 0.0235, t - 0.0015), (y - 0.0185, t), (y - 0.001, t)] if silver else [(y - 0.001, t - pull), (y - 0.0150, t - pull), (y - 0.0165, t - pull * 0.62), (y - 0.0235, t - pull * 0.50), (y - 0.0240, t - pull * 0.40), (y - 0.0165, t - 0.001), (y - 0.001, t)]
    parts.append(plate(soften(sec, 0.0025, 3), x1 - x0, "metal-silver-satin" if silver else BLACK, 0.0010, "yz", x0, angle=45))
    if silver:
        for s, x in ((-1, x0), (1, x1)): parts.append(plate(soften([(u + (0.0006 if u < y - 0.01 else 0), v) for u, v in sec], 0.0025, 3), 0.0022, "plastic-black-satin", 0.0006, "yz", x - (0.0022 if s < 0 else 0) + s * 0.0002, angle=45, role="dynamic"))
    return parts


def open_box(x0, x1, y0, y1, z0, z1, mat, t=0.012):
    """The body of a cabinet, with a recessed front so that gaps between drawers look deep."""
    r = 0.012; f = y0 + r; return [box("side", (x0, y0, z0), (x0 + t, y1, z1), mat, bevel=0.002), box("side", (x1 - t, y0, z0), (x1, y1, z1), mat, bevel=0.002), box("lid", (x0 + t - 0.001, y0 + 0.0005, z1 - t), (x1 - t + 0.001, y1, z1 - 0.0004), mat, bevel=0.0015), box("foot", (x0 + t - 0.001, y0 + 0.0005, z0 + 0.0004), (x1 - t + 0.001, y1, z0 + t), mat, bevel=0.0015), box("back", (x0 + t - 0.001, y1 - 0.004, z0 + t - 0.001), (x1 - t + 0.001, y1 - 0.0005, z1 - t + 0.001), mat, bevel=0), box("dark", (x0 + t - 0.001, f, z0 + t - 0.001), (x1 - t + 0.001, f + 0.002, z1 - t + 0.001), "backing-black", bevel=0)]


def rail_clip(x, z, y=-0.026):
    """The black plastic head that snaps over the wall rail; hooks grow out of it. Returns its parts."""
    kw = dict(role="dynamic"); return [plate(rrect(x - 0.021, z - 0.030, x + 0.021, z + 0.036, [0.004, 0.004, 0.014, 0.014], 5), 0.009, "plastic-black-satin", 0.0022, "xz", y - 0.009, **kw), box("grip", (x - 0.013, y - 0.0145, z + 0.012), (x + 0.013, y - 0.0085, z + 0.028), "plastic-black-satin", bevel=0.0022, **kw), box("claw", (x - 0.016, y - 0.002, z + 0.026), (x + 0.016, y + 0.012, z + 0.034), "plastic-black-satin", bevel=0.0018, **kw)]


def fork_hook(x, z, out=0.085, gap=0.022, y=-0.026, up=0.018):
    """A clip with two prongs of coated steel."""
    kw = dict(role="dynamic"); p = rail_clip(x, z, y)
    if gap > 0.03: p.append(box("wide", (x - gap / 2 - 0.006, y - 0.008, z - 0.020), (x + gap / 2 + 0.006, y - 0.001, z - 0.004), "plastic-black-satin", bevel=0.002, **kw))
    for s in (-1, 1): p.append(pipe([(x + s * gap / 2, y - 0.004, z - 0.012), (x + s * gap / 2, y - out + 0.004, z - 0.016), (x + s * gap / 2, y - out, z - 0.016 + up)], 0.0034, "rubber-black", bend=0.010, segments=8, **kw))
    return p


def bowed(x0, x1, yb, yf, z0, z1, mat, bow=0.008, r=0.014, bevel=0.006, n=12, **kw):
    """An appliance door: flat behind, softly bowed in front, round upright edges. yf: front at the edges, the middle comes `bow` further."""
    w = x1 - x0; front = [(x0 + w * i / n, yf - bow * (1 - (2 * i / n - 1) ** 2)) for i in range(n + 1)]; a, b = front[0], front[-1]
    left = [(a[0] + r - r * math.sin(t), a[1] + r - r * math.cos(t)) for t in (math.pi / 2 * (1 - k / 4) for k in range(5))]; right = [(b[0] - r + r * math.sin(t), b[1] + r - r * math.cos(t)) for t in (math.pi / 2 * k / 4 for k in range(5))]
    mid = [(x, y) for x, y in front if x0 + r * 1.3 < x < x1 - r * 1.3]; o = plate([(x0, yb)] + left + mid + right + [(x1, yb)], z1 - z0, mat, bevel, "xy", z0, segments=3, angle=30, **kw); return o
