"""Stuffed animals and small smooth figures: soft bodies grown together from round shapes, with eyes, beaks, and patches laid on."""
from kidkit import *
import kidsoft as soft


def ball(name, at, size, mat, turn=(0, 0, 0), sub=3, square=1.0, role="dynamic"):
    """An egg shape. size: half axes. square below 1 makes it boxier."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts: c = v.co; v.co = Vector([math.copysign(abs(q) ** square, q) * s for q, s in zip(c, size)])
    bm.transform(Matrix.Translation(at) @ (Matrix.Rotation(math.radians(turn[2]), 4, "Z") @ Matrix.Rotation(math.radians(turn[1]), 4, "Y") @ Matrix.Rotation(math.radians(turn[0]), 4, "X"))); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, 180); return o


def grow(name, shapes, mat, tris, voxel=0.004, soften=8, bumpy=0.0, scale=30, seams=(), flat=0.0, role="dynamic"):
    """Melts round shapes into one soft body. seams: (axis, place, depth) grooves where panels meet."""
    parts = [ball("part", *s[:2], mat, *s[2:]) for s in shapes]; o = join(name, parts); m = o.modifiers.new("melt", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    if not me.materials: me.materials.append(material(mat))
    for f in me.polygons: f.material_index = 0
    soft.relax(o, soften); N = soft.normals(o); P = soft.points(o)
    if bumpy: P += N * (bumpy * np.array([noise.noise(Vector(p) * scale) for p in P]))[:, None]
    for ax, where, deep in seams: P -= N * (deep * np.exp(-((P[:, ax] - where) / 0.0025) ** 2))[:, None]
    if flat: k = flat * 0.25; P[:, 2] = flat + k * np.logaddexp(0, (P[:, 2] - flat) / k)       # sits on the table: a broad flat underside
    me.vertices.foreach_set("co", P.ravel()); me.update()
    if me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    now = sum(len(p.vertices) - 2 for p in me.polygons)
    if now > tris: d = o.modifiers.new("less", "DECIMATE"); d.ratio = tris / now; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    o["role"] = role; smooth(o, 180); world_uv(o); return o


def patch(name, body, at, toward, rx, ry, mat, lift=0.0012, spin=0.0, rings=4, sides=18, dome=0.0):
    """A soft patch that lies on a body: a disk is pushed onto it along a direction."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(body, dg); z = Vector(toward).normalized(); x = Vector((0, 0, 1)).cross(z); x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0)); y = z.cross(x); q = Matrix.Rotation(spin, 3, z); x, y = q @ x, q @ y; c = Vector(at); bm = bmesh.new(); P = []
    def drop(p):
        h, n, _, _ = tree.ray_cast(p + z * 0.2, -z); return (h, n) if h else (p, z)
    h, n = drop(c); mid = bm.verts.new(h + n * (lift + dome)); prev = None
    for r in range(1, rings + 1):
        t = r / rings; row = []
        for k in range(sides): a = 2 * math.pi * k / sides; h, n = drop(c + x * rx * t * math.cos(a) + y * ry * t * math.sin(a)); row.append(bm.verts.new(h + n * (lift + dome * (1 - t * t)) * (1 if r < rings - 1 else 0.75)))
        for k in range(sides): bm.faces.new((mid, row[k], row[(k + 1) % sides]) if prev is None else (prev[k], row[k], row[(k + 1) % sides], prev[(k + 1) % sides]))
        prev = row
    row = []                                                 # the edge goes down into the body
    for k in range(sides): a = 2 * math.pi * k / sides; h, n = drop(c + x * (rx + lift * 0.4) * math.cos(a) + y * (ry + lift * 0.4) * math.sin(a)); row.append(bm.verts.new(h - n * 0.0015))
    for k in range(sides): bm.faces.new((prev[k], row[k], row[(k + 1) % sides], prev[(k + 1) % sides]))
    o = finish(name, bm, mat, "dynamic", 180, hard=False, fix=False); world_uv(o); return o


def belt(name, body, x0, x1, mid, mat, lift=0.002, cols=7, sides=36, lean=0.0):
    """A band of other fur around a body that lies along x."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get()); bm = bmesh.new(); R = []
    for i in range(cols + 2):
        t = min(max((i - 1) / (cols - 1), 0), 1); row = []
        for k in range(sides): a = 2 * math.pi * k / sides; u = Vector((0, math.cos(a), math.sin(a))); c = Vector((x0 + (x1 - x0) * t + lean * math.sin(a), mid[0], mid[1])); h, n, _, _ = tree.ray_cast(c + u * 0.3, -u); h = h or c; row.append(bm.verts.new(h + u * (-0.002 if i in (0, cols + 1) else lift)))
        R.append(row)
    for a, b in zip(R, R[1:]):
        for k in range(sides): bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    o = finish(name, bm, mat, "dynamic", 180, hard=False); world_uv(o); return o


def on(body, at, toward):
    """The point where a line from outside meets the body, and its normal."""
    from mathutils.bvhtree import BVHTree
    z = Vector(toward).normalized(); h, n, _, _ = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get()).ray_cast(Vector(at) + z * 0.3, -z); return h, n


def bead(at, toward, r, mat="plastic-black-gloss", flat=0.55):
    o = lathe("bead", [(r, 0), (r * 0.96, r * 0.22 * flat * 2), (r * 0.72, r * 0.62 * flat * 1.5), (r * 0.38, r * 0.85 * flat * 1.3), (0, r * flat * 1.2)], mat, segments=16, role="dynamic"); smooth(o, 180); return place(o, at, toward)


def ground(o, turn=0.0):
    """Puts the middle of the whole thing over 0,0 and its underside at 0."""
    all_ = [q for q in bpy.data.objects if q.type == "MESH"]
    for q in all_: q.data.transform(Matrix.Rotation(math.radians(turn), 4, "Z") @ q.matrix_basis); q.matrix_basis = Matrix.Identity(4)
    P = np.concatenate([soft.points(q) for q in all_]); lo, hi = P.min(0), P.max(0)
    for q in all_: q.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
    print("size", (hi - lo).round(3))
