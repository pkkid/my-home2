"""A cornhole board, lying flat: a plywood top with a round hole, a frame of planed lumber below it, and two legs with a crossbar that fold into the frame."""
from bl.common import *

W, L, TOP, DEEP = 0.61, 1.219, 0.0125, 0.0895; H = TOP + DEEP; R, HOLE = 0.0762, L / 2 - 0.2286; T = 0.038          # width, length, plywood, frame. The hole, seen from the middle. Thickness of the lumber
PLY, EDGE, WOOD, STEEL = "plywood-fir", "plywood-fir", "lumber-spruce", "steel-galvanized"


def grain(o, u0, v0, along):
    """Every board shows another part of the picture of the wood, with the grain along it on all of its faces."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); a = "xyz".index(along)
    for p in me.polygons:
        su, sv = material_spec(me.materials[p.material_index].name)["size_m"]; n = p.normal; k = max((i for i in range(3) if i != a), key=lambda i: abs(n[i])); b = 3 - a - k; ends = abs(n[a]) > 0.8
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = ((c[b] if ends else c[a]) / su + u0, (c[k] if ends else c[b]) / sv + v0)
    return o


def top():
    """A sheet with a rounded rim and a clean round hole whose edge is broken, as with sandpaper. Quads in rings around the hole, so that the shading stays flat."""
    N = 64; ring = lambda r, z: [bm.verts.new((r * math.cos(a), HOLE + r * math.sin(a), z)) for a in (i / N * 2 * math.pi for i in range(N))]; bm = bmesh.new(); e = 0.0025; z0, z1 = H - TOP, H
    def rim(inset, z):                                  # one point of the outer edge for every point of the hole, seen from its middle, with the corners among them
        hw, y0, y1 = W / 2 - inset, -L / 2 + inset - HOLE, L / 2 - inset - HOLE; pts = []
        for i in range(N):
            a = i / N * 2 * math.pi; c, s = math.cos(a), math.sin(a); k = min(hw / abs(c) if abs(c) > 1e-9 else 9, (y1 if s > 0 else -y0) / abs(s) if abs(s) > 1e-9 else 9); pts.append([c * k, s * k])
        for cx, cy in ((hw, y1), (-hw, y1), (-hw, y0), (hw, y0)): i = min(range(N), key=lambda j: math.hypot(pts[j][0] - cx, pts[j][1] - cy)); pts[i] = [cx, cy]
        return [bm.verts.new((x, y + HOLE, z)) for x, y in pts]
    rows = [ring(R, z0), ring(R, z1 - e), ring(R + e * 0.3, z1 - e * 0.3), ring(R + e, z1), rim(e, z1), rim(e * 0.3, z1 - e * 0.3), rim(0, z1 - e), rim(0, z0), ring(R, z0)]
    for a, b in zip(rows, rows[1:]):
        for i in range(N): bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("top"); bm.to_mesh(me); bm.free(); o = add("top", me, PLY); outward(o); harden(o, 40)
    o.data.materials.append(material(EDGE))
    for p in o.data.polygons: p.material_index = int(abs(p.normal.z) < 0.5 and math.hypot(p.center.x, p.center.y - HOLE) > R * 1.02)          # the layers show at the outer edge
    return grain(o, 0.1, 0.2, "y")


def lumber(lo, hi, u, v, along): return grain(box("lumber", lo, hi, WOOD, bevel=0.003), u, v, along)


def screw(x, y): o = lathe("screw", [(0, 0.0002), (0.0012, 0.0002), (0.0016, 0.0007), (0.0036, 0.0007), (0.0041, 0.0001), (0.0042, -0.001)], STEEL, segments=12); o.data.transform(Matrix.Translation((x, y, H))); world_uv(o); return o


def build():
    e = 0.001; x, y = W / 2 - e, L / 2 - e; z = H - TOP
    parts = [top(), lumber((-x, -y, 0), (-x + T, y, z), 0.3, 0.06, "y"), lumber((x - T, -y, 0), (x, y, z), 0.9, 0.35, "y"), lumber((-x + T, -y, 0), (x - T, -y + T, z), 0.2, 0.51, "x"), lumber((-x + T, y - T, 0), (x - T, y, z), 1.1, 0.8, "x"), lumber((-x + T, -T / 2 - 0.09, 0), (x - T, T / 2 - 0.09, z), 0.5, 0.2, "x")]
    for sx in (-1, 1):
        for k in range(5): parts.append(screw(sx * (W / 2 - 0.02), -L / 2 + 0.05 + k * (L - 0.1) / 4))
        for sy in (-1, 1): parts.append(screw(sx * 0.1, sy * (L / 2 - 0.02)))
        bolt = lathe("bolt", [(0, 0.004), (0.006, 0.0036), (0.0095, 0.0014), (0.0098, 0)], STEEL, segments=16); bolt.data.transform(Matrix.Translation((sx * (x - 0.0002), PIVOT[1], PIVOT[2])) @ Matrix.Rotation(sx * math.pi / 2, 4, "Y")); world_uv(bolt); parts.append(bolt)
    body = join("board", parts)
    # The legs, folded: they lie inside the frame, toward the middle, with a crossbar near their feet
    legs = []; lx = x - T - 0.004; wide = 0.064
    for s in (-1, 1):
        a = lumber((s * lx, PIVOT[1] - LEG, PIVOT[2] - wide / 2), (s * (lx - 0.032), PIVOT[1] + wide / 2, PIVOT[2] + wide / 2), 0.7 + s * 0.2, 0.6, "y")
        legs.append(a)
    legs.append(lumber((-lx + 0.032, PIVOT[1] - LEG + 0.03, PIVOT[2] - 0.019), (lx - 0.032, PIVOT[1] - LEG + 0.094, PIVOT[2] + 0.017), 0.15, 0.9, "x"))
    o = join("legs", legs); o["role"] = "dynamic"; o.pop("atlas", None); o.data.transform(Matrix.Translation(-Vector(PIVOT))); o.location = PIVOT
    return [body, o]


# Where the legs turn, and how long they are, so that the back edge is 30.5 cm high when the front edge stands on the ground. They stand upright then: 99.7 degrees from folded is 90 plus the slope of the board
SLOPE = math.asin((0.305 - H * 1) / L); PIVOT = (0, L / 2 - T - 0.044, 0.040)
LEG = (PIVOT[1] + L / 2) * math.sin(SLOPE) + PIVOT[2] * math.cos(SLOPE)
