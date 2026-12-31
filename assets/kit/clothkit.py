"""Helpers for the bedding of the primary bedroom, grown out of the ones the gray sofa uses (assets/kit/cushionkit.py).

The way of working: build a panel or cushion much finer than the browser could take, let Blender's cloth simulation settle it
(cloth a little larger than its filling, held short along the seams, so it puckers and creases by itself), then reduce it to a
budget and give the small mesh the surface directions of the fine one."""
import math
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform, delaunay_2d_cdt
from bl.common import add, join, material, material_spec
from cushionkit import (_inside, _retexture, collider, cushion, edge_distance, fill, normals, outline, points, relax, shade, skin, weld, welt, wobble)


# ---------------------------------------------------------------- a boxed cushion

def block(name, lo, hi, r, mat, step=0.03, warp=None, skip=()):
    """An upholstered block: a box with round edges and an even grid on every face, so it can be warped. skip: faces to leave out, such as "-z"."""
    lo, hi = Vector(lo), Vector(hi)
    steps = step if isinstance(step, tuple) else (step,) * 3
    def ticks(a, b, step):                                 # where grid lines run: close together around the rounding
        k = max(1, round((b - a - 2 * r) / step)); t = [r * math.tan(math.radians(g)) for g in (45, 30, 15)]
        return [a + r - v for v in t] + [a + r + (b - a - 2 * r) * i / k for i in range(k + 1)] + [b - r + v for v in t[::-1]]
    grid = [ticks(lo[i], hi[i], steps[i]) for i in range(3)]; bm = bmesh.new(); seen = {}
    def vert(p):
        q = Vector([min(max(p[i], lo[i] + r), hi[i] - r) for i in range(3)]); d = p - q
        if d.length > 1e-9: q += d.normalized() * r
        key = tuple(round(c, 5) for c in q)
        if key not in seen: seen[key] = bm.verts.new(warp(q) if warp else q)
        return seen[key]
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for side, w in (("-", lo[ax]), ("+", hi[ax])):
            if side + "xyz"[ax] in skip: continue
            for a, b in zip(grid[u], grid[u][1:]):
                for c, d in zip(grid[v], grid[v][1:]):
                    q = []
                    for x, y in ((a, c), (b, c), (b, d), (a, d)): p = Vector(); p[ax], p[u], p[v] = w, x, y; q.append(vert(p))
                    q = list(dict.fromkeys(q))
                    if len(q) > 2:
                        try: bm.faces.new(q if side == "+" else q[::-1])
                        except ValueError: pass
    bm.normal_update(); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); shade(o); return o


def lay(o):
    """Texture for a wrapped block: every side of the cloth keeps its scale, seen straight on."""
    from bl.common import world_uv
    world_uv(o)


# ---------------------------------------------------------------- cloth

def settle(o, frames=50, hold=None, hold_strength=1.0, slack=None, slack_amount=0.04, pressure=0.0, gravity=1.0, tension=20, bend=0.4, mass=0.35, self_hit=0.0, fluid=0.0, volume=None, quality=8, colliders=False, damping=1.0, sew=0.0, rest=None, tuck=0.0, pin=None):
    """Lets the mesh settle as cloth. hold: per point 0..1, how firmly the filling keeps it in place. slack: per point 0..1, times
    slack_amount: how much larger the cloth is than drawn (negative amounts shrink it). tuck: how much it is gathered where slack is 0."""
    s = bpy.context.scene; mod = o.modifiers.new("cloth", "CLOTH"); c, h = mod.settings, mod.collision_settings
    def group(name, w):
        g = o.vertex_groups.new(name=name); vals = np.round(np.clip(np.asarray(w, float), 0, 1), 3)
        for v in np.unique(vals): g.add(np.nonzero(vals == v)[0].tolist(), float(v), "REPLACE")
        return name
    c.quality, c.mass, c.air_damping, c.time_scale = quality, mass, damping, 1
    c.tension_stiffness = c.compression_stiffness = tension; c.shear_stiffness = tension * .4; c.bending_stiffness = bend; c.bending_damping = .5
    c.tension_damping = c.compression_damping = 10; c.effector_weights.gravity = gravity
    if hold is not None: c.vertex_group_mass = group("hold", hold); c.pin_stiffness = hold_strength
    if slack is not None: c.vertex_group_shrink = group("slack", slack); c.shrink_min, c.shrink_max = tuck, -slack_amount
    if pressure or fluid:
        c.use_pressure = True; c.uniform_pressure_force = pressure; c.fluid_density = fluid
        if volume: c.use_pressure_volume = True; c.target_volume = volume
    if sew: c.use_sewing_springs = True; c.sewing_force_max = sew
    if rest: c.rest_shape_key = rest
    h.use_collision = colliders; h.collision_quality = 4; h.distance_min = 0.003
    h.use_self_collision = bool(self_hit); h.self_distance_min = self_hit or 0.003
    s.frame_start, s.frame_end = 1, frames; mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1): s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).data; a = np.empty(len(ev.vertices) * 3, np.float32); ev.vertices.foreach_get("co", a)
    o.modifiers.clear(); o.vertex_groups.clear()
    if o.data.shape_keys: o.shape_key_clear()
    o.data.vertices.foreach_set("co", a); o.data.update(); s.frame_set(1); return o


# ---------------------------------------------------------------- from fine to light

def reduce(o, triangles, hide=None, symmetry=False):
    """Down to about `triangles`, spending them where the shape bends, with the shading of the fine mesh. hide(center, normal) drops faces nobody can see."""
    if hide:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if hide(f.calc_center_median(), f.normal)], context="FACES"); bm.to_mesh(o.data); bm.free()
    fine = o.copy(); fine.data = o.data.copy(); bpy.context.scene.collection.objects.link(fine); shade(fine)
    now = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if now > triangles:
        d = o.modifiers.new("less", "DECIMATE"); d.ratio = triangles / now; d.use_collapse_triangulate = True
    t = o.modifiers.new("shade", "DATA_TRANSFER"); t.object = fine; t.use_loop_data = True; t.data_types_loops = {"CUSTOM_NORMAL"}; t.loop_mapping = "POLYINTERP_NEAREST"
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = me; _true_normals(me)
    _retexture(o, fine); bpy.data.objects.remove(fine); return o


def _true_normals(me, most=55):
    """Inside a sharp crease the nearest point of the fine mesh can lie on the other wall, which leaves a black spot. There the small mesh uses its own directions."""
    n = len(me.loops); c = np.empty(n * 3, np.float32); me.corner_normals.foreach_get("vector", c); c = c.reshape(-1, 3); v = np.empty(n, int); me.loops.foreach_get("vertex_index", v); tri = v.reshape(-1, 3)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); f = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]); own = np.zeros_like(co)
    for k in range(3): np.add.at(own, tri[:, k], f)
    own /= np.maximum(np.linalg.norm(own, axis=1, keepdims=True), 1e-12); face = np.repeat(f / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12), 3, 0); bad = ((c * own[v]).sum(1) < math.cos(math.radians(most))) | ((c * face).sum(1) < math.cos(math.radians(most + 20)))
    fix = own[v]; weak = (fix * face).sum(1) < .2; fix = np.where(weak[:, None], face, fix); c = np.where(bad[:, None], fix, c); me.normals_split_custom_set([tuple(x) for x in c.tolist()])


# ---------------------------------------------------------------- pillows

def pillow(name, side, mat, triangles, lean=10, stuffing=1.3, seed=1, piping=0.0, step=0.0098, print_size=None, slack=0.042, bend=0.18, corner=0.012):
    """A square throw pillow: two panels sewn together, stuffed, standing on its lower edge and leaning back a little against a sofa.
    side: the size of the flat cover. print_size: the panels carry one picture of that size instead of a repeating cloth."""
    r = corner; h = side / 2; inward = lambda p: Vector((p.x * (1 + .020 * (1 - min(1, abs(p.y) / h) ** 2)), p.y * (1 + .020 * (1 - min(1, abs(p.x) / h) ** 2))))      # cut with a slight bow, because stuffing draws the edges in
    ring = outline([(-h, -h, r), (h, -h, r), (h, h, r), (-h, h, r)], step, inward); pts, tris, dist = fill(ring, step); n, m = len(ring), len(pts); su, sv = material_spec(mat).get("size_m", [1, 1])
    a = math.radians(lean); up, front = Vector((0, math.sin(a), math.cos(a))), Vector((0, -math.cos(a), math.sin(a)))
    def at(i, s): p = pts[i]; return Vector((p.x, 0, 0)) + up * (p.y + h + .02) + front * s * (.012 * (1 - math.exp(-dist[i] / .04)) + .02 * dist[i] * (1 + noise.noise(Vector((p.x * 6, p.y * 6, seed * 5.3 + s)))))
    back = {i: (i if i < n else m + i - n) for i in range(m)}; verts = [at(i, 1) for i in range(m)] + [at(i, -1) for i in range(n, m)]
    faces = list(tris) + [tuple(back[i] for i in reversed(t)) for t in tris]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); uv = me.uv_layers.new(name="UVMap")
    tu = (lambda p, s: (s * p.x / print_size + .5, p.y / print_size + .5)) if print_size else (lambda p, s: ((s * p.x + .3 * s) / su, p.y / sv))
    for k, poly in enumerate(me.polygons):
        t = tris[k] if k < len(tris) else tuple(reversed(tris[k - len(tris)]))
        for li, i in zip(poly.loop_indices, t): uv.data[li].uv = tu(pts[i], 1 if k < len(tris) else -1)
    o = add(name, me, mat, role="dynamic"); shade(o)
    seat = bpy.data.meshes.new("seat"); seat.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); seat = bpy.data.objects.new("seat", seat)
    bpy.context.scene.collection.objects.link(seat); collider(seat, .003, 30)
    w = np.ones(len(verts)); w[:n] = 0; near = np.array(dist + dist[n:]); w[(near > 0) & (near < .02)] = .5
    both = pts + pts[n:]; corner = np.array([min(1, max(0, (abs(p.x) + abs(p.y)) / h - 1.45) / .25) for p in both])
    settle(o, 32, hold=corner * .16, hold_strength=6, slack=w, slack_amount=.012, pressure=stuffing, gravity=0, tension=30, bend=1.5, mass=.25, quality=6, damping=3.0); co = points(o); deep = co @ np.array(front); print("stuffed", np.ptp(co, axis=0).round(3), "thick", np.ptp(deep).round(3))
    hold = np.full(len(w), .115); hold[:n] = .30; hold = np.maximum(hold, .36 * corner)      # stuffing fills the corners
    settle(o, 36, hold=hold, hold_strength=8, slack=w, slack_amount=slack, pressure=stuffing * .12, gravity=1, tension=30, bend=bend, mass=.3, colliders=True, quality=6, self_hit=.003, damping=2.0)
    bpy.data.objects.remove(seat)
    relax(o, 2); co, nr = points(o), normals(o); parts = [o]
    if piping: parts.append(welt("w", co[:n], co[:n] - co.mean(0) - np.outer((co[:n] - co.mean(0)) @ np.array(front), np.array(front)), mat, radius=piping, sides=4, longest=.035, tolerance=.0008, spread=125, lift=-.35)); parts[1]["role"] = "dynamic"
    extra = sum(len(p.vertices) - 2 for p in parts[1].data.polygons) if piping else 0; reduce(o, triangles - extra)
    if piping: o = join(name, parts)
    co = points(o); lo, hi = co.min(0), co.max(0); mid = (lo + hi) / 2; o.data.transform(Matrix.Translation((-mid[0], -mid[1], -lo[2]))); print(name, "size", (hi - lo).round(3)); return o
