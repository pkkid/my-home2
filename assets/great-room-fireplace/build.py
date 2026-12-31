"""Gas fireplace of the great room: rounded field stones set in mortar, a raised stone hearth, a white mantel with a deep crown, and a black insert with
louvers and logs behind glass. It stands in front of the wall. Origin: on the floor, on the wall, in the middle. The room is at y < 0."""
import random
from shapes import *
STONE, MORTAR, W, B = "stone-field-umber", "outside-mortar-brown", "paint-trim-white", "metal-black-powder"
HW, FACE, HEAD = .740, -.195, 1.165; OX, OZ0, OZ1 = .460, .125, .865


def clip(poly, a, b, c):
    """Keeps the part of a polygon where a*x + b*z <= c."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if dp <= 0: out.append(p)
        if dp * dq < 0: t = dp / (dp - dq); out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def cells(zone, seeds):
    for i, s in enumerate(seeds):
        x0, z0, x1, z1 = zone; poly = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        for j, t in enumerate(seeds):
            if i != j and poly: poly = clip(poly, 2 * (t[0] - s[0]), 2 * (t[1] - s[1]), t[0] ** 2 + t[1] ** 2 - s[0] ** 2 - s[1] ** 2)
        if len(poly) > 2: yield poly


def rock(poly, high, seed, to):
    """One stone: its outline with soft corners, rounded over toward the mortar."""
    r = random.Random(seed); c = Vector((sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))); P = [c + (Vector(p) - c) * max(.5, 1 - .0040 / max((Vector(p) - c).length, .02)) for p in poly]
    pts = []
    for a, b in zip(P, P[1:] + P[:1]): n = max(1, round((b - a).length / .035)); pts += [a.lerp(b, k / n) for k in range(n)]
    for _ in range(1): m = len(pts); pts = [pts[k - 1] * .25 + pts[k] * .5 + pts[(k + 1) % m] * .25 for k in range(m)]
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = []; S = material_spec(STONE)["size_m"][0]; du, dv = r.random(), r.random(); tx, tz = r.uniform(-.10, .10), r.uniform(-.10, .10)
    for f, h in ((1, 0), (.995, .45), (.955, .80), (.86, .97), (.60, 1.0), (.30, 1.0)):
        row = []
        for p in pts: q = c + (p - c) * f; d = q - c; k = h * high + (h > .4) * (d.x * tx + d.y * tz + .006 * noise.noise(Vector((q.x * 14, q.y * 14, seed)))); row.append(bm.verts.new(to(q.x + .004 * noise.noise(Vector((q.x * 30, q.y * 30, seed + 9))), q.y, max(k, h * .004))))
        L.append(row)
    mid = bm.verts.new(to(c.x, c.y, high)); n = len(pts)
    for A, C in zip(L, L[1:]):
        for k in range(n): bm.faces.new((A[k], A[(k + 1) % n], C[(k + 1) % n], C[k]))
    for k in range(n): bm.faces.new((L[-1][k], L[-1][(k + 1) % n], mid))
    for f in bm.faces:
        for l in f.loops: v = l.vert.co; l[uv].uv = ((v.x + v.y) / S + du, (v.z + v.y * .5) / S + dv)
    return finish("stone", bm, STONE, "shell", 60, hard=False)


def scatter(zone, step, seed):
    x0, z0, x1, z1 = zone; r = random.Random(seed); nz = max(1, round((z1 - z0) / step)); out = []
    for j in range(nz):
        nx = max(1, round((x1 - x0) / (step * 1.25))); [out.append((x0 + (i + .5 + (.28 if j % 2 else -.05) * (nx > 1)) * (x1 - x0) / nx + r.uniform(-.045, .045) * min(1, (x1 - x0) / .4), z0 + (j + .5) * (z1 - z0) / nz + r.uniform(-.035, .035))) for i in range(nx)]
    return out


def build():
    parts = []; front = lambda x, z, h: (x, FACE + .028 - h, z)
    # mortar body, open for the insert
    for a, b in (((-HW + .012, FACE + .028, .11), (-OX, 0, HEAD)), ((OX, FACE + .028, .11), (HW - .012, 0, HEAD)), ((-OX, FACE + .028, OZ1), (OX, 0, HEAD))): parts.append(box("mortar", a, b, MORTAR, 0))
    for o in parts: world_uv(o)
    k = 0
    for zone, step, seed in (((-HW, .115, -OX, HEAD), .20, 3), ((OX, .115, HW, HEAD), .20, 8), ((-OX, OZ1, OX, HEAD), .20, 5)):
        for poly in cells(zone, scatter(zone, step, seed)): k += 1; parts.append(rock(poly, .030 + .014 * random.Random(k).random(), k, front))
    for s in (-1, 1):
        for poly in cells((-.165, .115, 0, HEAD), scatter((-.165, .115, 0, HEAD), .17, 20 + s)): k += 1; parts.append(rock(poly, .020, k, lambda y, z, h, s=s: (s * (HW - .012 + h), y, z)))
    join("stones", parts)
    # hearth: two large slabs on a low base
    slabs = [box("base", (-.745, -.485, 0), (.745, 0, .075), STONE, .004)]
    for a, b in ((-.760, -.255), (-.252, .262), (.265, .760)): o = box("slab", (a, -.505, .074), (b, -.0005, .118), "stone-hearth-tan", .006); world_uv(o); shift_uv(o, a * 1.7, b); slabs.append(o)
    world_uv(slabs[0]); join("hearth", slabs)
    # mantel: frieze, stepped crown that returns to the wall, shelf
    z0 = HEAD - .010; hw, d = .775, .235; m = [box("frieze", (-hw, -d, z0), (hw, -.0005, z0 + .105), W, .003), box("bead", (-hw - .010, -d - .010, z0 + .012), (hw + .010, -.0005, z0 + .030), W, .004)]
    prof = [(0, .090)] + [(.012, .092), (.014, .104), (.020, .108)] + [(.020 + .062 * (1 - math.cos(t)), .110 + .062 * math.sin(t)) for t in (k * math.pi / 16 for k in range(1, 9))] + [(.086, .176), (.092, .179), (.092, .188)]
    bm = bmesh.new(); L = [[bm.verts.new(p) for p in ((-hw - o, 0, z0 + z), (-hw - o, -d - o, z0 + z), (hw + o, -d - o, z0 + z), (hw + o, 0, z0 + z))] for o, z in prof]
    for a, b in zip(L, L[1:]):
        for i in range(3): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); f = max(bm.faces, key=lambda f: -f.calc_center_median().y)
    if f.normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    o = finish("crown", bm, W, "shell", 35, fix=False); world_uv(o); m.append(o); m.append(box("shelf", (-hw - .108, -d - .108, z0 + .187), (hw + .108, -.0005, z0 + .213), W, .006)); fuse("mantel", m)
    # insert
    y = FACE + .012; p = [box("f", (-OX, y, OZ0), (-OX + .030, -.012, OZ1), B, .003), box("f", (OX - .030, y, OZ0), (OX, -.012, OZ1), B, .003), box("f", (-OX, y, OZ1 - .022), (OX, -.012, OZ1), B, .003), box("f", (-OX, y, OZ0), (OX, -.012, OZ0 + .012), B, .003)]
    for a, b, n in ((OZ1 - .150, OZ1 - .026, 5), (OZ0 + .016, OZ0 + .090, 3)):
        for i in range(n): z = a + (i + .5) * (b - a) / n; o = box("louver", (-OX + .028, -.011, -.0018), (OX - .028, .011, .0018), B, .0012); o.data.transform(Matrix.Translation((0, y + .016, z)) @ Matrix.Rotation(math.radians(38), 4, "X")); p.append(o)
        p.append(box("dark", (-OX + .02, y + .032, a - .004), (OX - .02, y + .036, b + .004), "plastic-black-matte", 0))
    g0, g1 = OZ0 + .094, OZ1 - .154; e = .026
    for a, b in (((-OX + .030, y + .006, g0), (OX - .030, y + .022, g0 + e)), ((-OX + .030, y + .006, g1 - e), (OX - .030, y + .022, g1)), ((-OX + .030, y + .006, g0), (-OX + .030 + e, y + .022, g1)), ((OX - .030 - e, y + .006, g0), (OX - .030, y + .022, g1))): p.append(box("door", a, b, B, .003))
    p += [box("fire", (-OX + .03, -.020, g0), (OX - .03, -.013, g1), "firebrick-black", 0), box("floor", (-OX + .03, y + .02, g0 - .004), (OX - .03, -.014, g0 + .010), "firebrick-black", 0)]; p += [box("side", (s * (OX - .036) - .004, y + .02, g0), (s * (OX - .036) + .004, -.014, g1), "firebrick-black", 0) for s in (-1, 1)]; p.append(box("ceil", (-OX + .03, y + .02, g1 - .004), (OX - .03, -.014, g1), "firebrick-black", 0)); fuse("insert", p)
    logs = []
    for i, (pts, r) in enumerate(((((-.30, -.050, .045), (-.05, -.046, .055), (.30, -.052, .042)), .036), (((-.24, -.105, .034), (.02, -.112, .040), (.27, -.100, .032)), .028), (((-.18, -.062, .105), (-.02, -.085, .085), (.14, -.112, .070)), .024), (((.20, -.060, .100), (.10, -.085, .088), (.02, -.112, .078)), .021))):
        o = tube("log", [Vector(q) + Vector((0, 0, g0)) for q in pts], [r, r * 1.08, r * .9], "bark-oak", segments=14, role="shell")
        for v in o.data.vertices: q = noise.noise_vector(v.co * 26 + Vector((i * 3, 0, 0))); v.co += Vector((q.x * .006, q.y * .004, q.z * .006))
        world_uv(o); logs.append(o)
    rnd = random.Random(4)
    for i in range(34): logs.append(stone("ember", (rnd.uniform(-.36, .36), rnd.uniform(-.13, -.04), g0 + .014), (rnd.uniform(.018, .034),) * 3, "stone-lava-dark", i, detail=1, role="shell"))
    fuse("logs", logs); pane("glass", [(-OX + .05, y + .014, g0 + .02), (OX - .05, y + .014, g0 + .02), (OX - .05, y + .014, g1 - .02), (-OX + .05, y + .014, g1 - .02)])
