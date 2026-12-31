"""Wide flared bowl of green mosaic glass on a silver ring with four small feet, filled with pine cones."""
from shapes import *


def cone(L, R, seed):
    bm = bmesh.new(); n = 42; ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        t = (i + .5) / n; r = R * math.sin(math.pi * min(1, .16 + .80 * t)) ** .7; a = i * ga + seed; z = L * t; w = .0095 * (1.1 - .55 * t) * R / .024; o = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-o.y, o.x, 0)); up = Vector((0, 0, 1)); c = o * r + up * z
        P = [o * r * .3 + up * (z - .002), c - s * w + up * .001, c + o * .003 + up * .005, c + s * w + up * .001]; V = [bm.verts.new(q) for q in P] + [bm.verts.new(q - up * .0028 - o * .001) for q in P]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (1, 5, 6, 2), (2, 6, 7, 3)): bm.faces.new([V[k] for k in f])
    q = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1)
    for v in q["verts"]: v.co = Vector((v.co.x * R * .55, v.co.y * R * .55, L * .48 + v.co.z * L * .46))
    o = finish("cone", bm, "wood-walnut", "dynamic", 30); world_uv(o); return o


def build():
    S = "metal-pewter-brushed"; out = smooth_line([(0.070, 0.062), (0.120, 0.078), (0.175, 0.112), (0.222, 0.146), (0.258, 0.158)], 18); prof = [(0, 0.058)] + out + [(0.2600, 0.1605), (0.2580, 0.1630)] + [(r - 0.004, z + 0.0050) for r, z in out[-2::-1]] + [(0, 0.064)]
    b = turned("bowl", prof, "mosaic-green", 64, angle=60, around=True, role="dynamic"); m = [turned("ring", [(0.074, 0.042), (0.098, 0.040), (0.112, 0.046), (0.114, 0.058), (0.108, 0.074), (0.102, 0.070), (0.100, 0.056), (0.074, 0.052)], S, 48, role="dynamic")]
    for k in range(4): a = math.tau * k / 4 + .4; c, s = math.cos(a), math.sin(a); m.append(rod("foot", smooth_line([(0.100 * c, 0.100 * s, 0.050), (0.112 * c, 0.112 * s, 0.032), (0.104 * c, 0.104 * s, 0.014), (0.116 * c, 0.116 * s, 0.0062)], 10), [0.008, 0.008, 0.0075, 0.007, 0.0065, 0.006, 0.006, 0.006, 0.006, 0.0062, 0.0062], S, 10))
    for o in m: o["role"] = "dynamic"
    fuse("base", m); cones = []; rng = random.Random(3)
    for i, (x, y, z) in enumerate(((-.075, -.03, .098), (.0, -.075, .099), (.078, -.02, .098), (.05, .065, .099), (-.04, .07, .098), (.0, .0, .128), (-.125, .045, .122), (.125, .055, .124))): o = cone(rng.uniform(.062, .078), rng.uniform(.023, .028), i); o.data.transform(Matrix.Translation((0, 0, -.034))); o.data.transform(Matrix.Translation((x, y, z + .012)) @ Matrix.Rotation(rng.uniform(0, 6.3), 4, "Z") @ Matrix.Rotation(math.radians(rng.uniform(62, 108)), 4, "X")); cones.append(o)
    fuse("cones", cones)
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH": o.data.transform(Matrix.Scale(0.875, 4)); world_uv(o) if o.name == "cones" else None
