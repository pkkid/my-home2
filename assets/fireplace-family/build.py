"""The fireplace of the family room: brick breast from floor to ceiling, white painted mantel, black insert with logs behind glass (unlit),
and a flush granite hearth. Origin: on the floor, in the middle of the brick, on the back wall. The room is at y < 0."""
import random
from openkit import *
from mathutils import noise
from bl.common import material_spec

HW, DEEP, TOP = 0.9315, 0.155, 2.439                    # half the width of the brick, how far it stands out, its height
CX = -0.035; FACE = -0.5145; BLACK = "metal-black-powder"   # middle and front of the mantel
WIDE, HEAD = 0.560, 1.090                               # the one large opening in the front board: half its width, its height
LEFT, LINTEL = -0.460, 0.970                            # a filler board 2 cm behind it closes the top and the left: what stays open
LEG = 0.775                                             # half the width of the mantel's body


def quad(name, corners, mat, uv=None, **kw):
    bm = bmesh.new(); bm.faces.new([bm.verts.new(c) for c in corners]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); world_uv(o); return o


def shifted(o, du, dv):
    su, sv = material_spec(o.data.materials[0].name)["size_m"]
    for d in o.data.uv_layers[0].data: d.uv = (d.uv[0] + du / su, d.uv[1] + dv / sv)
    return o


def brick():
    y = -DEEP; low = 1.10; a, b = CX - LEG + 0.03, CX + LEG - 0.03; r = HW - 0.030
    parts = [quad("b", [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], "brick-fireplace") for x0, x1, z0, z1 in ((-HW, r, low, TOP), (-HW, a, 0, low), (b, r, 0, low))]
    join("brick", parts); box("edge-trim", (r, -DEEP - 0.012, 0), (HW, 0, TOP), TRIM, bevel=0.0025)


def mantel():
    W = "paint-trim-white"; parts = []; back = -DEEP; x0, x1 = CX - LEG, CX + LEG; plinth, crown = 0.220, 1.150
    face = lambda x, X, z, Z, y=FACE: quad("m", [(x, y, z), (X, y, z), (X, y, Z), (x, y, Z)], W)
    # front board: two legs and a head around one large opening
    e = 0.0025; outline = [(x0, 0), (CX - WIDE - e, 0), (CX - WIDE - e, HEAD + e), (CX + WIDE + e, HEAD + e), (CX + WIDE + e, 0), (x1, 0), (x1, crown), (x0, crown)]; bm = bmesh.new(); out = [bm.verts.new((px, FACE, pz)) for px, pz in outline]
    for t in tessellate_polygon([[v.co for v in out]]):
        f = bm.faces.new([out[i] for i in t]); f.normal_update()
        if f.normal.y > 0: f.normal_flip()
    parts.append(_o("m", bm, W)); parts.append(ring("m", legs(CX - WIDE, 0, CX + WIDE, HEAD), [(-e, FACE), (-e * 0.3, FACE + e * 0.3), (0, FACE + e), (0, FACE + 0.021)], W, closed=False))
    # filler behind it: one board across the top, one down the left; the right side stays open to the edge of the leg
    fy = FACE + 0.020; parts.append(box("m", (CX - WIDE - 0.03, fy, LINTEL), (CX + WIDE + 0.03, fy + 0.018, HEAD + 0.03), W, bevel=0.0012)); parts.append(box("m", (CX - WIDE - 0.03, fy + 0.0015, 0.0045), (CX + LEFT, fy + 0.018, LINTEL - 0.0008), W, bevel=0.0012))
    for s, x in ((-1, x0), (1, x1)): parts.append(quad("m", [(x, back, 0), (x, FACE, 0), (x, FACE, crown), (x, back, crown)][:: 1 if s < 0 else -1][:: 1], W))
    # fluted strips on the outer edge of both legs, on plinths
    for s in (-1, 1):
        a, b = sorted((CX + s * LEG, CX + s * (LEG - 0.100))); sec = [(a, 0), (a, -0.012), (a + 0.0015, -0.014)]; pitch = 0.0165; m = (a + b) / 2
        for k in range(5): c = m + (k - 2) * pitch; sec += [(c + 0.0058 * math.cos(t), -0.014 + 0.0050 * math.sin(t)) for t in (math.pi - math.pi * j / 6 for j in range(7))]
        sec += [(b - 0.0015, -0.014), (b, -0.012), (b, 0)]; bm = bmesh.new(); lo, hi = [[bm.verts.new((x, FACE + d, z)) for x, d in sec] for z in (plinth + 0.002, crown + 0.004)]
        for k in range(len(sec) - 1): bm.faces.new((lo[k], lo[k + 1], hi[k + 1], hi[k]))
        parts.append(_o("m", bm, W, 32))
        parts.append(box("m", (a - 0.004, FACE - 0.022, 0.0045), (b + 0.004, FACE + 0.002, plinth), W, bevel=0.002))
    join("mantel-body", parts)
    # stepped molding under the shelf, and the shelf, both returned to the brick
    depth = -DEEP - FACE; base = crown - 0.006
    cove = [(0.026 + 0.034 * (1 - math.cos(t)), base + 0.030 + 0.036 * math.sin(t)) for t in (k * math.pi / 12 for k in range(7))]
    rise = [(0, base), (0.017, base), (0.019, base + 0.002), (0.019, base + 0.014), (0.0225, base + 0.0175), (0.026, base + 0.022), *cove, (0.066, base + 0.068), (0.066, base + 0.080)]
    wrap("mantel-crown", rise, depth, W); z = base + 0.080; o = 0.090
    wrap("mantel-shelf", [(0.060, z), (o - 0.006, z), (o - 0.001, z + 0.003), (o, z + 0.008), (o, z + 0.021), (o - 0.0025, z + 0.027), (o - 0.009, z + 0.031)], depth, W, cap=True)


def wrap(name, rise, depth, mat, cap=False):
    """A molding around the front and both sides of the mantel. rise: (out, z)."""
    bm = bmesh.new(); a, b = CX - LEG, CX + LEG; loops = [[bm.verts.new(p) for p in ((a - d, -DEEP, z), (a - d, FACE - d, z), (b + d, FACE - d, z), (b + d, -DEEP, z))] for d, z in rise]
    for p, q in zip(loops, loops[1:]):
        for k in range(3): bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    if cap: bm.faces.new(loops[-1])
    return _o(name, bm, mat, 40)


def _o(name, bm, mat, angle=40, **kw): me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); harden(o, angle); return o


def bark(points, radius, seed):
    """A split-free log with rough bark and sawn ends, for the fire."""
    a, b = Vector(points[0]), Vector(points[1]); L = (b - a).length; d = (b - a).normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); u = s.cross(d); n, m = 22, 26; su, sv = material_spec("bark-oak")["size_m"]
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rows = []
    for i in range(n + 1):
        t = i / n; row = []; mid = a + d * L * t + u * 0.012 * noise.noise(Vector((t * 2.2, seed, 0))) + s * 0.014 * noise.noise(Vector((t * 2.0, seed, 5)))
        for k in range(m):
            w = 2 * math.pi * k / m; c, e = math.cos(w), math.sin(w); q = Vector((c * 2.2, e * 2.2, t * L * 9 + seed)); r = radius * (1 + 0.10 * noise.noise(q * 0.6) + 0.07 * noise.noise(Vector((c * 6, e * 6, t * L * 6 + seed))) + 0.035 * noise.noise(Vector((c * 15, e * 15, t * L * 22 + seed))))
            row.append(bm.verts.new(mid + (s * c + u * e) * r * (0.94 if i in (0, n) else 1)))
        rows.append(row)
    for i in range(n):
        for k in range(m):
            j = (k + 1) % m; f = bm.faces.new((rows[i][k], rows[i][j], rows[i + 1][j], rows[i + 1][k]))
            for l, (ii, kk) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))): l[uv].uv = (kk / m * 2 * math.pi * radius / su + seed * 0.3, L * ii / n / sv + seed * 0.17)
    for row, way in ((rows[0], 1), (rows[-1], -1)):
        c = bm.verts.new(sum((v.co for v in row), Vector()) / m)
        for k in range(m):
            f = bm.faces.new((row[k], row[(k + 1) % m], c)); f.material_index = 1
            for l in f.loops: q = l.vert.co - c.co; l[uv].uv = (q.dot(s) + 0.4 * seed, q.dot(u) + 0.23 * seed)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("log"); bm.to_mesh(me); bm.free(); o = add("log", me, ["bark-oak", "wood-oak"], role="dynamic"); smooth(o, 60); return o


def insert():
    # measured with a camera fitted to two frames: flush with the filler at the left, 0.12 of dark recess at the right
    f = FACE + 0.042; y = f + 0.050; xa, xb = CX + LEFT + 0.001, CX + 0.442; x = (xa + xb) / 2; hw = (xb - xa) / 2; h0, h1 = 0.0045, 0.955; gx, g0, g1 = 0.376, 0.210, 0.775; stile = 0.064
    # the black recess the insert stands in, 5 cm deeper than its front
    s = rect(xa, h0, xb, h1); o0, o1, l = CX + LEFT - 0.001, CX + WIDE + 0.001, LINTEL + 0.001
    bm = bmesh.new(); big = [bm.verts.new((px, y, pz)) for px, pz in rect(o0, h0, o1, l)(0)]; hole = [bm.verts.new((px, y, pz)) for px, pz in s(0.004)]; flat = big + hole
    for t in tessellate_polygon([[v.co for v in big], [v.co for v in hole]]):
        q = bm.faces.new([flat[i] for i in t]); q.normal_update()
        if q.normal.y > 0: q.normal_flip()
    join("surround", [_o("r", bm, BLACK), ring("r", legs(o0, 0, o1, l), [(0, FACE + 0.0205), (0, y)], BLACK, closed=False)]); parts = []
    vents = [rect(x - hw + stile + 0.003, a, x + hw - stile - 0.003, b) for a, b in ((0.787, 0.928), (0.044, 0.160))]; door = rect(x - gx, g0, x + gx, g1)
    bm = bmesh.new(); edge = [bm.verts.new((px, f, pz)) for px, pz in s(0.002)]; cuts = [[bm.verts.new((px, f, pz)) for px, pz in q(0)] for q in (door, *vents)]; flat = edge + [v for c in cuts for v in c]
    for t in tessellate_polygon([[v.co for v in edge]] + [[v.co for v in c] for c in cuts]):
        g = bm.faces.new([flat[i] for i in t]); g.normal_update()
        if g.normal.y > 0: g.normal_flip()
    parts.append(_o("i", bm, BLACK)); parts.append(ring("i", s, [(0, y + 0.001), (0, f + 0.002), (0.0006, f + 0.0006), (0.002, f)], BLACK))
    for a, b in ((xa, xa + stile), (xb - stile, xb)): parts.append(box("i", (a, f - 0.006, h0), (b, f + 0.002, h1), BLACK, bevel=0.0015))      # flat trim strips at both sides
    for q in vents: parts.append(ring("i", q, [(0, f), (0, f + 0.034)], BLACK))
    for zc, tall in [(0.8035 + 0.0335 * k, 0.034) for k in range(4)] + [(0.058 + 0.029 * k, 0.029) for k in range(4)]:      # broad slats, thin dark lines between them
        v = box("i", (x - hw + stile + 0.003, -0.0008, -tall / 2), (x + hw - stile - 0.003, 0.0008, tall / 2), BLACK, bevel=0.0006); v.rotation_euler = (math.radians(-30), 0, 0); v.location = (0, f + 0.011, zc); parts.append(v)
    parts.append(box("i", (CX + 0.306, f - 0.007, 0.166), (CX + 0.350, f + 0.001, 0.176), BLACK, bevel=0.002))      # latch
    parts.append(ring("i", door, soft([(-0.004, f), (-0.004, f - 0.004), (0.022, f - 0.004), (0.026, f + 0.001), (0.030, f + 0.005), (0.030, f + 0.012)], 0.0015), BLACK))
    join("insert", parts)
    for name, q in (("vent-dark-top", vents[0]), ("vent-dark-bottom", vents[1])): quad(name, [(px, f + 0.034, pz) for px, pz in q(0)], "backing-black")
    pane("glass", door(0.028), f + 0.008)
    # the firebox behind the glass
    b0, b1, bx, tz = f + 0.012, -0.075, gx + 0.010, g1 + 0.02; z = g0 - 0.030; i = 0.075
    faces = [[(x - bx, b0, z), (x + bx, b0, z), (x + bx - i, b1, z), (x - bx + i, b1, z)], [(x - bx + i, b1, z), (x + bx - i, b1, z), (x + bx - i, b1, tz), (x - bx + i, b1, tz)], [(x - bx, b0, z), (x - bx + i, b1, z), (x - bx + i, b1, tz), (x - bx, b0, tz)], [(x + bx - i, b1, z), (x + bx, b0, z), (x + bx, b0, tz), (x + bx - i, b1, tz)], [(x - bx + i, b1, tz), (x + bx - i, b1, tz), (x + bx, b0, tz), (x - bx, b0, tz)]]
    box_ = [quad("f", q, "firebrick-black") for q in faces]; join("firebox", box_)
    ym = (b0 + b1) / 2 + 0.01; iron = []
    for k in range(7): u = x - 0.225 + 0.075 * k; iron.append(tube("g", [Vector((u, ym - 0.105, z + 0.105)), Vector((u, ym - 0.100, z + 0.062)), Vector((u, ym - 0.03, z + 0.052)), Vector((u, ym + 0.10, z + 0.055))], [0.0065] * 4, "iron-black-satin", segments=8, role="dynamic"))
    for yy in (ym - 0.070, ym + 0.085): iron.append(tube("g", [Vector((x - 0.245, yy, z + 0.050)), Vector((x, yy, z + 0.050)), Vector((x + 0.245, yy, z + 0.050))], [0.0062] * 3, "iron-black-satin", segments=8, role="dynamic"))
    for u in (-0.19, 0.19):
        for yy in (ym - 0.070, ym + 0.085): iron.append(tube("g", [Vector((x + u, yy, z - 0.004)), Vector((x + u, yy, z + 0.05))], [0.006] * 2, "iron-black-satin", segments=8, role="dynamic"))
    join("grate", iron)
    logs = [bark([(x - 0.265, ym - 0.045, z + 0.107), (x + 0.250, ym - 0.030, z + 0.112)], 0.047, 1.0), bark([(x - 0.230, ym + 0.062, z + 0.112), (x + 0.262, ym + 0.052, z + 0.108)], 0.050, 2.7), bark([(x - 0.205, ym + 0.030, z + 0.192), (x + 0.150, ym - 0.030, z + 0.200)], 0.043, 4.1), bark([(x - 0.020, ym - 0.035, z + 0.185), (x + 0.215, ym + 0.045, z + 0.218)], 0.034, 6.3)]
    join("logs", logs)
    # gas: a burner pipe in front of the logs, embers around it, and a stand-in for the flames that only the light bakes see (web/src/engine/fire.ts draws the real ones)
    join("pipe", [tube("p", [Vector((x - 0.27, ym - 0.112, z + 0.020)), Vector((x, ym - 0.112, z + 0.020)), Vector((x + 0.27, ym - 0.112, z + 0.020))], [0.010] * 3, "iron-black-satin", segments=12, role="dynamic")]); r = random.Random(3); coals = []
    for k in range(64):
        q = r.uniform(0.008, 0.017); u, v = x + r.uniform(-0.26, 0.26), ym + (r.uniform(-0.100, -0.080) if k % 3 == 0 else r.uniform(-0.055, 0.075)); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=q); o = bpy.context.object; me = o.data; bpy.data.objects.remove(o)
        for w in me.vertices: w.co *= 1 + 0.45 * noise.noise(w.co / q * 0.9 + Vector((k * 3.1, 0, 0)))
        me.transform(Matrix.Translation((u, v, z + q * 0.45)) @ Matrix.Diagonal((1.25, 1, 0.75, 1))); c = add("c", me, "ember-gas", role="light"); smooth(c, 60); world_uv(c); coals.append(c)
    e = join("embers", coals); e["role"] = "light"
    for k, (u, wide, tall, back) in enumerate(((-0.17, 0.09, 0.17, -0.10), (-0.04, 0.10, 0.22, -0.10), (0.11, 0.10, 0.18, -0.10), (0.20, 0.06, 0.13, -0.10), (-0.10, 0.12, 0.30, 0.01), (0.08, 0.12, 0.33, 0.01))): f_ = lathe(f"flame-{k}", [(0, 0), (wide * 0.36, tall * 0.10), (wide * 0.42, tall * 0.30), (wide * 0.24, tall * 0.65), (0, tall)], "ember-gas", segments=10, role="light"); f_.data.transform(Matrix.Translation((x + u, ym + back, z + 0.035)) @ Matrix.Diagonal((1, 0.45, 1, 1)))


def hearth():
    x0, x1 = 1.184 - 1.154 - 0.965, 1.184 - 1.154 + 0.965; y0, y1 = -1.1245, -DEEP; t = 0.0045; w = 0.032; p = 0.305
    o = quad("hearth", [(x0 + w, y0 + w, t), (x1 - w, y0 + w, t), (x1 - w, y1, t), (x0 + w, y1, t)], "granite-hearth"); mid = (x0 + x1) / 2; shifted(o, -(mid - p / 2), -(y0 + w))      # a tile in the middle, whole tiles at the front
    strips_ = []
    for a, b in (((x0, y0, 0), (x1, y0 + w, t)), ((x0, y0 + w, 0), (x0 + w, y1, t)), ((x1 - w, y0 + w, 0), (x1, y1, t))): strips_.append(box("s", a, b, "wood-tan-natural", bevel=0.0018))
    su, sv = material_spec("wood-tan-natural").get("size_m", [1, 1])
    for k, s in enumerate(strips_):
        uv = s.data.uv_layers.get("UVMap") or s.data.uv_layers.new(name="UVMap")
        for q in s.data.polygons:
            for l in q.loop_indices: c = s.data.vertices[s.data.loops[l].vertex_index].co; along, across = (c.x, c.y + c.z) if not k else (c.y, c.x + c.z); uv.data[l].uv = (along / su + 0.29 * k, across / sv + 0.37 * k)
    join("hearth-strip", strips_)


def build(): brick(); mantel(); insert(); hearth(); finish()
