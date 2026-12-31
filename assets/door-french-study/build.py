"""The french doors between the great room and the study: two white leaves with 3 x 5 panes and round nickel knobs. They open into the study. Behind the glass, on the study side, taupe cloth hangs between two thin rods."""
from winkit import *

T = 0.035


def cloth(name, x0, x1, z0, z1, y, seed):
    """Cloth gathered on a rod at the top and bottom, tight, with small folds that run down."""
    n, m = 90, 6; bm = bmesh.new(); g = []
    for j in range(m + 1):
        z = z0 + (z1 - z0) * j / m; row = []
        for k in range(n + 1): u = k / n; f = 0.0036 * (math.sin(u * 64 + seed) + 0.7 * math.sin(u * 37 + seed * 2 + j * 0.05)); row.append(bm.verts.new((x0 + (x1 - x0) * u, y + f, z)))
        g.append(row)
    for a, b in zip(g, g[1:]):
        for k in range(n): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    front = bm.faces[:]; twin = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + front)["geom"]; bmesh.ops.translate(bm, vec=(0, 0.0008, 0), verts=[v for v in twin if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.reverse_faces(bm, faces=[f for f in twin if isinstance(f, bmesh.types.BMFace)])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, "fabric-door-taupe", role="dynamic"); smooth(o, 80); world_uv(o); return o


def build():
    h = Hole("study-doors"); H = h.half; w = h.w / 2 - 0.0165; top = h.z1; door_frame(h.x0, h.x1, top, H, T, split=False)
    for k, s in ((1, 1), (2, -1)):                          # s: which way the leaf lies from its hinges
        x0, x1 = sorted((s * 0.0015, s * w)); g = (x0 + 0.112, 0.235, x1 - 0.112, top - 0.135); X = -s * (h.w / 2 - 0.0145)
        d = leaf(f"leaf-{k}", x0, x1, 0.010, top - 0.0155, T, window=g, bars=(3, 5), bar=0.0135, half=0.0125); e = s * (w - 0.058); q = []
        for side, y, out in (("in", 0.0, -1), ("out", T, 1)): parts = []; knob(e, y, 0.93, out, NICKEL, parts); join(f"knob-{k}-{side}", parts).parent = d
        c = cloth(f"cloth-{k}", g[0] - 0.012, g[2] + 0.012, g[1] - 0.004, g[3] + 0.004, -0.0135, k * 1.7); c.parent = d
        for z in (g[1] - 0.010, g[3] + 0.010): q.append(tube("r", [Vector((g[0] - 0.024, -0.0135, z)), Vector(((x0 + x1) / 2, -0.0135, z)), Vector((g[2] + 0.024, -0.0135, z))], [0.0032] * 3, "metal-nickel-antique", segments=8, role="dynamic"))
        for z in (g[1] - 0.010, g[3] + 0.010):
            for x in (g[0] - 0.024, g[2] + 0.024): q.append(box("r", (x - 0.006, -0.018, z - 0.007), (x + 0.006, 0.0005, z + 0.007), "metal-nickel-antique", bevel=0.0015, role="dynamic"))
        join(f"rods-{k}", q).parent = d
        if s < 0: box("astragal", (-w - 0.0005 - 0.012, T, 0.012), (-w + 0.018, T + 0.008, top - 0.018), DOOR, bevel=0.002, role="dynamic").parent = d      # covers the gap on the side of the great room
        hinges(f"hinge-{k}", d, 0.0, s, (0.22, 1.02, 1.82), "metal-nickel-brushed", T, jamb_name=f"jamb-hinges-{k}", at=(X, -H, 0)); hang(d, X, -H)
    finish()
