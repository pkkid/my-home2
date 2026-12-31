"""The wide overhead garage door: four insulated steel sections, four windows with 4 x 2 panes in the top one, hinges, rollers, tracks, springs, cables, and bare posts.
z = 0 is the garage floor. The door stands on the room side of the wall, as real ones do.
Every section is an object of its own that turns around its lower hinge pins and carries its hinges and rollers. overhead.py in this folder knows its way."""
from openkit import *
from overhead import FACE, H, HALF, PINS, W, along

T, WALL, D = 0.045, HALF, H - 2.13                      # D: how much taller it is than an 7 ft door
ZINC = "steel-galvanized"


def hinge(x, z, flip=False):
    """A diamond hinge over the joint of two sections."""
    parts = []                                            # the lower leaf with its rivets, then the upper one with the barrel
    for s in (-1, 1):
        q = [(x - 0.030, z + s * 0.004), (x + 0.030, z + s * 0.004), (x + 0.030, z + s * 0.022), (x + 0.010, z + s * 0.074), (x - 0.010, z + s * 0.074), (x - 0.030, z + s * 0.022)]; parts.append(plate("h", q if s > 0 else q[::-1], FACE, 0.0026, ZINC, role="dynamic"))
        parts += [spun([(0, 0.0062), (0.0036, 0.0058), (0.0056, 0.0026)], x + u, FACE, z + s * v, -1, ZINC, 8) for u, v in ((-0.018, 0.020), (0.018, 0.020), (0, 0.058))]
    b = lathe("h", [(0, 0), (0.0075, 0), (0.0075, 0.056), (0, 0.056)], ZINC, segments=14, role="dynamic"); b.rotation_euler = (0, math.radians(90), 0); b.location = (x - 0.028, FACE - 0.010, z); parts.append(b); return parts


def lip(x0, x1, y, z, r=0.030, t=0.006, most=78):
    """A rounded steel lip on top of a section. It bends around the hinge pins and hides inside the section above, up to the sharpest bend in the track."""
    a = [math.radians(-10 + (most + 10) * k / 9) for k in range(10)]; q = [(y + r * math.cos(b), z + r * math.sin(b)) for b in a] + [(y + (r + t) * math.cos(b), z + (r + t) * math.sin(b)) for b in reversed(a)]
    bm = bmesh.new(); ends = [[bm.verts.new((x, *p)) for p in q] for x in (x0, x1)]
    for k in range(len(q)): bm.faces.new((ends[0][k], ends[0][k - 1], ends[1][k - 1], ends[1][k]))
    for e in ends: bm.faces.new(e)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("lip"); bm.to_mesh(me); bm.free(); o = add("lip", me, "paint-door-white"); o["role"] = "dynamic"; harden(o, 40); return o


def build():
    n = 4; h = H / n; x1 = W / 2 + 0.008; bead = [(-0.026, 0), (-0.025, 0.004), (-0.010, 0.006), (0.003, 0.004), (0.006, -0.004), (0.008, -0.013)]; steel = "paint-door-white"
    out_panel = [(0, 0), (0.004, -0.006), (0.012, -0.007), (0.022, -0.001), (0.030, 0.0005)]; pitch = (2 * x1 - 0.05) / 4; col = [(-x1 + 0.045 + pitch * k, -x1 + 0.045 + pitch * k + pitch - 0.040) for k in range(4)]
    for k in range(n):
        z0, z1 = h * k + (0.012 if not k else 0.0006), h * (k + 1) - 0.0006; top = k == n - 1; w = [(a + 0.055, z0 + 0.120, b - 0.055, z1 - 0.115) for a, b in col] if top else []
        for side in ("in", "out"):                       # inside is flat steel, outside has long raised panels
            d = leaf(f"section-{k + 1}", -x1, x1, z0, z1, T, panels=[] if top or side == "in" else [(a, z0 + 0.085, b, z1 - 0.085) for a, b in col], windows=w, bars=(4, 2) if top else None, mat=steel, both=True, role="shell", profile=out_panel, bead=bead, bar=0.011, half=0.011)
            kids = {c.name.split(".")[0]: c for c in d.children}
            drop = [f"section-{k + 1}-back"] if side == "in" else ["", f"section-{k + 1}-edge"] + [c for c in kids if "grid" in c or "pane" in c]
            for c in drop:
                if c: bpy.data.objects.remove(kids.pop(c))
            keep = list(kids.values()) + ([d] if side == "in" else [])
            for c in kids.values(): c.parent = None
            if side == "out": bpy.data.objects.remove(d)
            for c in keep:
                if "pane" not in c.name: c["section"] = k + 1
    for o in bpy.data.objects: o.location.y = FACE
    apply_all = [o for o in bpy.data.objects]
    for o in apply_all: o.data.transform(Matrix.Translation(o.location)); o.location = (0, 0, 0)
    panes = [o for o in bpy.data.objects if o.get("role") == "glass"]
    for k, o in enumerate(sorted(panes, key=lambda o: o.data.vertices[0].co.x)): o.name = f"pane-{k + 1}"

    hard, on = [], {k: [] for k in range(1, n + 1)}        # what never moves, and what goes along with each section
    # hinges at both ends and in the middle of each joint
    for k in range(1, n):
        for x in (-x1 + 0.055, -x1 / 2, 0, x1 / 2, x1 - 0.055): q = hinge(x, h * k); on[k] += q[:4]; on[k + 1] += q[4:]
    for q_, base in ((4, H - 0.090), (2, h * 2 - 0.110)):     # stiffening rails, one along the top and one on the second section
        hat = [(FACE, base), (FACE - 0.002, base), (FACE - 0.002, base + 0.012), (FACE - 0.034, base + 0.016), (FACE - 0.034, base + 0.038), (FACE - 0.002, base + 0.042), (FACE - 0.002, base + 0.054), (FACE, base + 0.054)]
        bm = bmesh.new(); r = [[bm.verts.new((x, y, z)) for y, z in soft(hat, 0.0015)] for x in (-x1 + 0.01, x1 - 0.01)]
        for k in range(len(r[0]) - 1): bm.faces.new((r[0][k + 1], r[1][k + 1], r[1][k], r[0][k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("strut"); bm.to_mesh(me); bm.free(); o = add("strut", me, ZINC); harden(o, 40)
        if min(o.data.polygons, key=lambda p: p.center.y).normal.y > 0: o.data.flip_normals(); harden(o, 40)
        on[q_].append(o)
    for k in range(3): on[k + 1].append(strips("ribs", [((-x1 + 0.004, h * k + z), (x1 - 0.004, h * k + z)) for z in (h * j / 6 for j in range(1, 6))], FACE, -1, steel, 0.0035, 0.0012))      # pressed lines run along the inside
    on[4].append(box("h", (-0.014, FACE - 0.0025, h * 3 + 0.060), (0.014, FACE, H - 0.088), ZINC, bevel=0.0008, role="dynamic"))
    for s in (-1, 1): on[1].append(box("h", (s * (x1 - 0.020) - 0.045, FACE - 0.003, 0.014), (s * (x1 - 0.020) + 0.020 * s, FACE, 0.110), ZINC, bevel=0.0008, role="dynamic")); on[4].append(box("h", (s * (x1 - 0.050) - 0.030, FACE - 0.003, 1.945 + D), (s * (x1 - 0.050) + 0.030, FACE, 2.020 + D), ZINC, bevel=0.0008, role="dynamic"))
    for k in range(1, n): on[k].append(lip(-x1, x1, *along(PINS[k])))      # the tongue in each joint keeps daylight out, also while the joint bends
    on[4].append(box("top-seal", (-x1, FACE + 0.015, H - 0.0015), (x1, -WALL + 0.0005, H + 0.012), "rubber-black", bevel=0.001, role="dynamic"))      # lies on the door against the wall, or daylight shows over the top
    on[1].append(box("bottom-seal", (-x1, FACE + 0.004, 0.0008), (x1, FACE + T - 0.004, 0.0135), "rubber-black", bevel=0.003, role="dynamic"))

    # tracks: a C of thin steel, open toward the door, up, around, and back under the ceiling
    ty, R, back = FACE - 0.038, 0.305, -2.72; path = [(ty, 0.03), (ty, 1.0), (ty, 1.965 + D)] + [(ty - R + R * math.cos(a), 1.965 + D + R * math.sin(a)) for a in (math.pi / 2 * j / 10 for j in range(1, 11))] + [(-1.4, 2.273 + D), (back, 2.280 + D)]
    t = 0.0022; w, g = 0.0255, 0.022; sec = [(0, -w), (g, -w), (g, -w + 0.007), (g - t, -w + 0.007), (g - t, -w + t), (t, -w + t), (t, w - t), (g - t, w - t), (g - t, w - 0.007), (g, w - 0.007), (g, w), (0, w)]
    for s, side in ((-1, "left"), (1, "right")):
        tx = s * (x1 + 0.030); run(f"track-{side}", [(-s * u, v) for u, v in sec][:: s], [(tx, y, z) for y, z in path], ZINC, angle=40)
        o = box(f"post-{side}", (s * (x1 + 0.004), -WALL - 0.038, 0), (s * (x1 + 0.096), -WALL, 2.50 + D), "timber-raw-post", bevel=0.004); uv = o.data.uv_layers.new(name="UVMap")
        for p in o.data.polygons:                        # grain runs up the post
            for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; uv.data[l].uv = (c.z / 2.048 + 0.13 * s, ((c.x if abs(p.normal.y) > 0.5 else c.y) + s * 0.31) / 1.024)
        for z in (0.35, 1.15, 2.00): hard += [box("h", (tx + s * 0.0005, ty + 0.020, z - 0.030), (tx + s * 0.003, -WALL - 0.036, z + 0.030), ZINC, bevel=0.0006, role="dynamic"), box("h", (tx + s * 0.0005, -WALL - 0.041, z - 0.030), (tx + s * 0.045, -WALL - 0.038, z + 0.030), ZINC, bevel=0.0006, role="dynamic")]
        for k, z in enumerate(PINS):                                                  # rollers
            yy = ty if z < 1.98 + D else ty - 0.002; c = lathe("h", [(0, 0), (0.0205, 0), (0.0225, 0.0025), (0.0225, 0.0075), (0.0205, 0.010), (0.006, 0.010)], "plastic-white", segments=14, role="dynamic"); c.rotation_euler = (0, math.radians(-90 * s), 0); c.location = (tx - s * 0.004, yy, z); on[min(k, 3) + 1].append(c)
            q = lathe("h", [(0, 0), (0.0052, 0), (0.0052, 0.085), (0, 0.085)], ZINC, segments=10, role="dynamic"); q.rotation_euler = (0, math.radians(-90 * s), 0); q.location = (tx - s * 0.012, yy, z); on[min(k, 3) + 1].append(q)
        hard += [box("h", (tx + s * 0.001, back + 0.020, 2.24 + D), (tx + s * 0.004, back + 0.055, 2.549 + D), ZINC, bevel=0.0008, role="dynamic"), box("h", (tx - s * 0.030, back + 0.052, 2.24 + D), (tx + s * 0.004, back + 0.055, 2.549 + D), ZINC, bevel=0.0008, role="dynamic")]
        hard.append(box("h", (tx + s * 0.001, ty - 0.30, 2.285 + D), (tx + s * 0.004, -WALL - 0.036, 2.320 + D), ZINC, bevel=0.0008, role="dynamic"))

    wires = []                                             # they wind up on the drums, so they get shorter
    # the shaft over the door with its spring, drums, and bearings
    sy, sz = -WALL - 0.095, 2.345 + D; end = x1 + 0.055; bar = lambda a, b, r, m, seg=16: (lambda o: (setattr(o, "rotation_euler", (0, math.radians(90), 0)), setattr(o, "location", (a, sy, sz)), o)[2])(lathe("h", [(0, 0), (r, 0), (r, b - a), (0, b - a)], m, segments=seg, role="dynamic"))
    hard.append(bar(-end, end, 0.0127, ZINC)); coil("spring-1", 0.045, 0.95, sy, sz, 0.030, 0.0032, 0.0105, "metal-black", 9); coil("spring-2", -0.95, -0.045, sy, sz, 0.030, 0.0032, 0.0105, "metal-black", 9)
    for a, b, r in ((0.020, 0.046, 0.036), (0.95, 0.995, 0.036), (0.995, 1.008, 0.028), (-0.062, -0.036, 0.036), (-0.995, -0.95, 0.036), (-1.008, -0.995, 0.028)): hard.append(bar(a, b, r, ZINC, 22))
    hard += [box("h", (0.004, sy - 0.045, sz - 0.050), (0.008, -WALL - 0.020, sz + 0.050), ZINC, bevel=0.001, role="dynamic"), box("h", (-0.055, -WALL - 0.020, 2.200 + D), (0.070, -WALL, 2.490 + D), "paint-door-white", bevel=0.003, role="dynamic")]
    for s in (-1, 1):
        x = s * (x1 + 0.012); p = [(0, 0), (0.052, 0), (0.052, 0.004), (0.047, 0.005), (0.047, 0.030), (0.052, 0.031), (0.052, 0.035), (0.020, 0.036), (0.020, 0.052), (0, 0.052)]; d = lathe("h", p, "metal-aluminum-satin", segments=28, role="dynamic"); d.rotation_euler = (0, math.radians(-90 * s), 0); d.location = (x, sy, sz); hard.append(d)
        hard.append(plate("h", [(s * (x1 + 0.044) - 0.0015, 2.26 + D), (s * (x1 + 0.044) + 0.0015, 2.26 + D), (s * (x1 + 0.044) + 0.0015, 2.40 + D), (s * (x1 + 0.044) - 0.0015, 2.40 + D)], -WALL - 0.036, 0.110, ZINC, role="dynamic"))
        wires.append(tube("h", [Vector((s * (x1 - 0.008), sy + 0.047, sz)), Vector((s * (x1 - 0.004), FACE - 0.012, 1.2)), Vector((s * (x1 - 0.002), FACE - 0.010, 0.075))], [0.0016] * 3, ZINC, segments=6, role="dynamic"))
    for o in [*hard, *wires, *(o for q in on.values() for o in q)]: apply_transform_(o)
    join("hardware", hard); pivot(join("cables", wires), (0, sy + 0.047, sz))
    for k in on:
        at = (0, *along(PINS[k - 1])); o = join(f"section-{k}", [*(o for o in bpy.data.objects if o.get("section") == k), *on[k]]); o.pop("section", None); o["role"] = "dynamic"; pivot(o, at)
        if k == n:
            for q in panes: q.data.transform(Matrix.Translation(-Vector(at))); q.parent = o
    finish()


def pivot(o, at): o.data.transform(Matrix.Translation(-Vector(at))); o.location = at; return o


def apply_transform_(o): o.data.transform(o.matrix_basis); o.matrix_basis = Matrix()
