"""A light navy jacket with a zipper that hangs by the loop in its collar. Front and back are cut flat, sewn along the seams, and dropped onto the
hook by Blender's cloth simulation. The wall is y = 0, the loop lies on the hook at x = 0, y = -0.036, z = 0."""
import random
from garagekit import *
from mathutils.geometry import delaunay_2d_cdt

CLOTH, LINE, BLK, SIL = "fabric-shell-navy", "fabric-speaker-black", "plastic-black-satin", "metal-silver-satin"
STEP, HOOK = 0.0115, V((0, -0.036, 0))
# half of the pattern, from the middle of the collar to the middle of the hem: (x, z), and whether the edge that follows is open
HALF = [((0.000, 0.052), True), ((0.080, 0.050), False), ((0.086, 0.000), False), ((0.225, -0.052), False), ((0.268, -0.092), False), ((0.500, -0.575), True), ((0.400, -0.622), False), ((0.268, -0.292), False), ((0.262, -0.420), False), ((0.256, -0.690), True), ((0.000, -0.700), True)]


def outline():
    full = [(p, o) for p, o in HALF] + [((-HALF[k][0][0], HALF[k][0][1]), HALF[k - 1][1]) for k in range(len(HALF) - 2, 0, -1)]; pts, seam = [], []
    for k, (a, op) in enumerate(full):
        b = full[(k + 1) % len(full)][0]; a, b = V((*a, 0)), V((*b, 0)); n = max(1, round((b - a).length / STEP))
        for i in range(n): pts.append(a.lerp(b, i / n)); seam.append(not op or (i == 0 and not full[k - 1][1]))
    return pts, seam


def inside(x, z, ring):
    c = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a.y > z) != (b.y > z) and x < (b.x - a.x) * (z - a.y) / (b.y - a.y) + a.x: c = not c
    return c


def pattern():
    """Even triangles inside the outline; a straight column of points runs down the middle for the zipper."""
    ring, seam = outline(); pts = [p.to_2d() for p in ring]; h = STEP * math.sqrt(3) / 2; far = lambda q: min((q - (a + (b - a) * max(0, min(1, (q - a).dot(b - a) / (b - a).length_squared)))).length for a, b in zip(ring, ring[1:] + ring[:1]))
    for j in range(85):
        for i in range(-50, 51):
            q = V(((i + 0.5 * (j % 2)) * STEP, 0.05 - j * h, 0))
            if abs(q.x) < STEP * 0.6: q.x = 0.0
            if inside(q.x, q.y, ring) and far(q) > STEP * 0.62: pts.append(q.to_2d())
    seen, uniq = set(), []
    for k, q in enumerate(pts):
        key = (round(q.x, 5), round(q.y, 5))
        if k < len(ring) or key not in seen: uniq.append(q)
        seen.add(key)
    co, _, faces, *_ = delaunay_2d_cdt(uniq, [], [list(range(len(ring)))], 1, 1e-7); assert len(co) == len(uniq); return uniq, [tuple(f) for f in faces], len(ring), seam


def drop():
    """Sews front and back together and lets them hang. Returns the object, its flat coordinates, and lists of its points."""
    pts, tris, n, seam = pattern(); rnd = random.Random(4); v, front, back = [], [], []
    for side in (0, 1):
        for k, q in enumerate(pts):
            if side and k < n and seam[k]: back.append(front[k]); continue
            edge = k < n and seam[k]; y = -0.036 - (0.016 if edge else (0.034 if side == 0 else 0.0)) + rnd.uniform(-0.0008, 0.0008); (back if side else front).append(len(v)); v.append((q.x, y, q.y))
    f = [tuple(front[i] for i in t) for t in tris] + [tuple(back[i] for i in t[::-1]) for t in tris]; me = bpy.data.meshes.new("jacket"); me.from_pydata(v, [], f); lay = me.uv_layers.new(name="UVMap"); su, sv = material_spec(CLOTH)["size_m"]
    for p in me.polygons:
        s = 0 if p.index < len(tris) else 1; t = tris[p.index % len(tris)]; t = t[::-1] if s else t
        for l, i in zip(p.loop_indices, t): lay.data[l].uv = (pts[i].x / su + s * 0.37, pts[i].y / sv + s * 0.21)
    o = bpy.data.objects.new("jacket", me); bpy.context.scene.collection.objects.link(o); me.materials.append(bpy.data.materials.get(CLOTH) or __import__("bl.common", fromlist=["material"]).material(CLOTH))
    pin = o.vertex_groups.new(name="pin"); pin.add([back[k] for k, q in enumerate(pts) if abs(q.x) < 0.026 and q.y > 0.040], 1.0, "REPLACE"); band = o.vertex_groups.new(name="band"); band.add([a[k] for a in (front, back) for k, q in enumerate(pts) if q.y < -0.655 and abs(q.x) < 0.27], 1.0, "REPLACE")
    cuff = lambda q: abs(q.x) > 0.30 and (abs(q.x) - 0.45) * 0.42 - (q.y + 0.5985) * 0.907 > -0.045; band.add([a[k] for a in (front, back) for k, q in enumerate(pts) if cuff(q)], 1.0, "REPLACE")
    stiff = o.vertex_groups.new(name="stiff"); stiff.add([front[k] for k, q in enumerate(pts) if abs(q.x) < 0.020], 1.0, "REPLACE"); stiff.add([a[k] for a in (front, back) for k, q in enumerate(pts) if q.y > 0.004 and abs(q.x) >= 0.020], 0.45, "REPLACE")
    # the wall
    w = bpy.data.meshes.new("wall"); w.from_pydata([(-1, 0, -1.4), (1, 0, -1.4), (1, 0, 0.5), (-1, 0, 0.5)], [], [(0, 1, 2, 3)]); wall = bpy.data.objects.new("wall", w); bpy.context.scene.collection.objects.link(wall); c = wall.modifiers.new("c", "COLLISION"); wall.collision.thickness_outer = 0.004; wall.collision.cloth_friction = 12
    m = o.modifiers.new("cloth", "CLOTH"); s = m.settings; s.quality = 9; s.mass = 0.18; s.air_damping = 2.0; s.tension_stiffness = s.compression_stiffness = 22; s.shear_stiffness = 9; s.bending_stiffness = 0.7; s.tension_damping = s.compression_damping = 8; s.shear_damping = 6; s.bending_damping = 0.6; s.vertex_group_bending = "stiff"; s.bending_stiffness_max = 7; s.vertex_group_mass = "pin"; s.pin_stiffness = 1; s.vertex_group_shrink = "band"; s.shrink_min = 0.0; s.shrink_max = 0.20; s.use_pressure = True; s.uniform_pressure_force = 0.08; s.use_pressure_volume = False
    k = m.collision_settings; k.collision_quality = 4; k.distance_min = 0.003; k.use_self_collision = True; k.self_distance_min = 0.0035; k.self_friction = 6
    sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 170; m.point_cache.frame_start, m.point_cache.frame_end = 1, 170
    for fr in range(1, 171): sc.frame_set(fr)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.vertex_groups.clear(); o.data = me; bpy.data.objects.remove(wall); sc.frame_set(1); return o, pts, front, back, n, seam


def stripe(line, sides, wide, mat, lift=0.0012, thick=0.0016):
    """A band that lies on the cloth along a line of points. sides: direction of its width at each point; out: away from the cloth."""
    secs = []
    for k, (q, (s, up)) in enumerate(zip(line, sides)): secs.append([q + s * a * wide / 2 + up * (lift + b * thick) for a, b in ((-1, 0), (1, 0), (0.92, 1), (-0.92, 1))])
    return loft(secs, mat, 50, sharp=False, role="dynamic")


def build():
    o, pts, front, back, n, seam = drop(); me = o.data; P = [v.co.copy() for v in me.vertices]; me.calc_loop_triangles(); N = [V(x.vector) for x in me.vertex_normals]; parts = []
    free = {i for k in range(n) if not seam[k] or not seam[k - 1] for i in (front[k], back[k])}; count = {}
    for t in me.polygons:
        for e in t.edge_keys: count[e] = count.get(e, 0) + 1
    for r in range(6):                                     # irons out the triangles of the simulation; open edges only follow their own line
        S = [V() for _ in P]; C = [0] * len(P)
        for (a, b), c in count.items():
            for i, j in ((a, b), (b, a)):
                if i not in free or c == 1: S[i] += P[j]; C[i] += 1
        P = [q.lerp(S[i] / C[i], 0.5 if i in free else 0.4 if r < 3 else 0.0) if C[i] else q for i, q in enumerate(P)]
    for _ in range(5): R = {front[k]: (P[front[k]] * 2 + P[front[k - 1]] + P[front[(k + 1) % n]]) / 4 for k in range(n) if seam[k] and seam[k - 1]}; P = [R.get(i, q) for i, q in enumerate(P)]      # even seams
    for v, q in zip(me.vertices, P): v.co = q
    me.update(); N = [V(x.vector) for x in me.vertex_normals]
    if sum(N[i].y for i in front) > 0: N = [-x for x in N]; me.flip_normals()
    # zipper down the middle of the front: tape, teeth, puller
    mid = sorted((k for k, q in enumerate(pts) if abs(q.x) < 1e-6), key=lambda k: -pts[k].y); line = [P[front[k]] for k in mid]; near = lambda k, s: min((j for j, q in enumerate(pts) if q.x * s > STEP * 0.4 and abs(q.y - pts[k].y) < STEP * 0.8), key=lambda j: abs(pts[j].x) + abs(pts[j].y - pts[k].y)); sides = []
    for a, k in enumerate(mid): s = (P[front[near(k, 1)]] - P[front[near(k, -1)]]).normalized(); d = (line[min(a + 1, len(line) - 1)] - line[max(a - 1, 0)]).normalized(); up = s.cross(d); up = up if up.dot(N[front[k]]) > 0 else -up; sides.append(((s - d * s.dot(d)).normalized(), up.normalized()))
    for _ in range(3): line = line[:1] + [line[k] * 0.5 + (line[k - 1] + line[k + 1]) * 0.25 for k in range(1, len(line) - 1)] + line[-1:]; up_ = [V(u) for _, u in sides]; sd = [V(q) for q, _ in sides]; sides = [((sd[max(k - 1, 0)] + sd[k] * 2 + sd[min(k + 1, len(sd) - 1)]).normalized(), (up_[max(k - 1, 0)] + up_[k] * 2 + up_[min(k + 1, len(sd) - 1)]).normalized()) for k in range(len(sd))]
    parts += [stripe(line, sides, 0.022, LINE, 0.0010, 0.0012), stripe(line, sides, 0.0058, SIL, 0.0020, 0.0014)]; a = 5; s, up = sides[a]; d = (line[a + 1] - line[a]).normalized(); e = line[a] + up * 0.0040; m = Matrix((s, -up, -d)).transposed().to_4x4(); m.translation = e
    for q in (box("slider", (-0.0050, -0.0020, -0.0060), (0.0050, 0.0020, 0.0060), SIL, bevel=0.0012, role="dynamic"), plate(rrect(-0.0035, -0.0330, 0.0035, -0.0040, 0.0030, 3), 0.0018, SIL, 0.0005, "xz", -0.0040, role="dynamic")): bake(q); q.data.transform(m); parts.append(q)
    # pocket openings: welts that follow the cloth
    bvh = __import__("mathutils.bvhtree", fromlist=["BVHTree"]).BVHTree.FromPolygons([(q.x, q.y, 0) for q in pts], [t for t in FACES], all_triangles=True)
    from mathutils.geometry import barycentric_transform
    def on(x, z):
        _, _, i, _ = bvh.find_nearest((x, z, 0)); t = FACES[i]; A = [V((pts[j].x, pts[j].y, 0)) for j in t]; q = barycentric_transform(V((x, z, 0)), *A, *[P[front[j]] for j in t]); w = barycentric_transform(V((x, z, 0)), *A, *[N[front[j]] for j in t]); return q, w.normalized()
    for s in (-1, 1):
        L = [on(s * (0.105 + 0.060 * t), -0.430 - 0.130 * t) for t in (k / 10 for k in range(11))]; W = []
        for k, (q, w) in enumerate(L): d = (L[min(k + 1, 10)][0] - L[max(k - 1, 0)][0]).normalized(); W.append((d.cross(w).normalized(), w))
        parts.append(stripe([q for q, _ in L], W, 0.017, CLOTH, 0.0004, 0.0024))
    # lining: near the openings the cloth gets an inside, joined at the edge
    openk = [k for k in range(n) if not seam[k] or not seam[k - 1] or not seam[(k + 1) % n]]; reach = {id_: min((pts[k] - pts[j]).length for j in openk) for id_, k in [(front[k], k) for k in range(len(pts))] + [(back[k], k) for k in range(len(pts))]}
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); vs = {}; su, sv = 0.2, 0.2; T = 0.0022
    for p in me.polygons:
        if all(reach[i] < 0.085 for i in p.vertices):
            for i in p.vertices:
                if i not in vs: vs[i] = bm.verts.new(P[i] - N[i] * T * (1 if reach[i] > 1e-6 else 0.0))
            f = bm.faces.new([vs[i] for i in reversed(p.vertices)])
            for l, i in zip(f.loops, reversed(p.vertices)): l[lay].uv = (P[i].x / su, P[i].z / sv)
    li = bpy.data.meshes.new("lining"); bm.to_mesh(li); bm.free(); lo = add("lining", li, LINE, role="dynamic"); smooth(lo, 180); parts.append(lo); smooth(o, 180)
    line_ = {front[k] for k in range(n)}; g = o.vertex_groups.new(name="free"); g.add([i for i in range(len(P)) if reach.get(i, 1) > STEP * 1.2 and i not in line_], 1.0, "REPLACE"); m = o.modifiers.new("d", "DECIMATE"); m.ratio = 0.72; m.vertex_group = "free"; m.vertex_group_factor = 1.0; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.vertex_groups.clear(); o.data = me; smooth(o, 180)
    # the loop, from the collar over the hook
    L = [P[back[k]] for k, q in enumerate(pts) if q.y > 0.040 and abs(q.x) < 0.026]; top = max(q.z for q in L); c = sum(L, V()) / len(L); c.z = top; H = c + V((0, -0.004, 0.024))
    loop = [c + V((-0.024, -0.0032, -0.020)), c + V((-0.0225, -0.0035, -0.002)), c + V((-0.013, -0.0040, 0.0185)), H, c + V((0.013, -0.0040, 0.0185)), c + V((0.0225, -0.0035, -0.002)), c + V((0.024, -0.0032, -0.020))]; parts.append(pipe(rounded(loop, 0.009, 4), 0.0021, LINE, bend=0, segments=8, role="dynamic"))
    parts += [box("tack", c + V((s * 0.024 - 0.0045, -0.0048, -0.024)), c + V((s * 0.024 + 0.0045, -0.0016, -0.016)), LINE, bevel=0.001, role="dynamic") for s in (-1, 1)]
    j = fuse("jacket", [o] + parts, "dynamic"); j.data.transform(Matrix.Translation(HOOK + V((0, 0, 0.0028)) - H)); j.data.update()


FACES = []
_pattern = pattern


def pattern():
    r = _pattern(); FACES[:] = r[1]; return r
