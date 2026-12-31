"""Wood board held by a black steel strap that runs around it as a low rail. Back at y=0.07."""
from bathkit import *

W, D = 0.590, 0.140; IRON = "metal-black"


def strip(pts, z0, z1, t=0.0022):
    """Flat steel bent along a line (x, y), standing upright."""
    P = np.array(pts); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); N = np.column_stack([d[:, 1], -d[:, 0]]); Q = P - N * t; e = 0.0004
    rings = [[(*(p if o else q), z) for o, z in ((1, z0 + e), (1, z1 - e), (0.5, z1), (0, z1 - e), (0, z0 + e), (0.5, z0))] for p, q in zip(P, Q)]; o = loft("strap", rings, IRON, first=True, last=True, role="shell", flat=True, angle=40); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); harden(o, 40); world_uv(o); return o


def shelf(z, bar=False, seed=1):
    b = D / 2; x = W / 2; wood = box("board", (-x + 0.0026, -b + 0.0026, z), (x - 0.0026, b, z + 0.0150), "wood-shelf-walnut-dark", bevel=0.0016); grain(wood, "x", seed); r = 0.007; arc = lambda cx, cy, a0: [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a0 + 90, 6)]
    line = [(-x, b - 0.0022), (-x, 0.0)] + arc(-x + r, -b + r, 180) + [(0, -b)] + arc(x - r, -b + r, 270) + [(x, 0.0), (x, b - 0.0022)]; rail = strip(line, z + 0.0340, z + 0.0500); parts = [rail]
    for s in (-1, 1):                                       # wall plates with a screw, and the arms under the board
        a, c = sorted((s * x, s * (x - 0.020))); parts += [box("plate", (a, b - 0.0022, z - 0.0022), (c, b, z + 0.0500), IRON, bevel=0.0005), box("arm", (min(s * (x - 0.0025), s * (x - 0.0205)), -b + 0.024, z - 0.0022), (max(s * (x - 0.0025), s * (x - 0.0205)), b - 0.001, z + 0.0001), IRON, bevel=0.0004), turned("screw", [(0.0040, 0.0), (0.0036, 0.0013), (0, 0.0022)], "metal-nickel", segments=12, at=(s * (x - 0.010), b - 0.0022, z + 0.0250), toward=(0, -1, 0)), box("side", (s * x, b - 0.018, z - 0.0022), (s * (x - 0.0022), b, z + 0.0345), IRON, bevel=0.0004)]
    if bar:
        u, r2 = 0.210, 0.008; zz = z - 0.0400; c = lambda cx, a0: [(cx + r2 * math.cos(math.radians(a)), -0.048, zz + r2 + r2 * math.sin(math.radians(a))) for a in np.linspace(a0, a0 + 90, 5)]; parts.append(rod("bar", [(-u, -0.048, z + 0.0005), (-u, -0.048, z - 0.015)] + c(-u + r2, 180) + [(0, -0.048, zz)] + c(u - r2, 270) + [(u, -0.048, z - 0.015), (u, -0.048, z + 0.0005)], 0.0030, IRON, 10, role="shell"))
        for s in (-1, 1): parts.append(box("tab", (s * u - 0.008, -0.056, z - 0.0018), (s * u + 0.008, -0.040, z + 0.0001), IRON, bevel=0.0004))
    fuse("shelf", [wood] + parts)
