"""Dark cherry nightstand: slab top with a small overhang, corner posts that run down into tapered legs, two drawers with slim bow pulls."""
from bl.common import *
from boards import grain

M, IN = "wood-espresso", "wood-maple"
W, H = 0.43, 0.53; F, B = -0.262, 0.28                         # front and back of the top
X, FY, BY = W / 2 - 0.009, F + 0.009, B - 0.006                # outside of the body


def part(lo, hi, along, seed, mat=M, bevel=0.0012): return grain(box("part", lo, hi, mat, bevel=bevel), along, seed)


def pull(z, y):
    """A slim bar that bows away from the drawer, wider in the middle, on two small feet."""
    n, w = 14, 0.056; bm = bmesh.new(); rings = []
    for i in range(n + 1):
        t = i / n * 2 - 1; x = t * w; out = 0.004 + 0.015 * (1 - t * t); hh = 0.0022 + 0.0022 * (1 - t * t); th = 0.0024
        rings.append([bm.verts.new((x, y - out - dy, z + dz)) for dy, dz in ((th, hh * 0.55), (th * 0.6, hh), (-th * 0.6, hh), (-th, hh * 0.55), (-th, -hh * 0.55), (-th * 0.6, -hh), (th * 0.6, -hh), (th, -hh * 0.55))])
    for a, b in zip(rings, rings[1:]):
        for i in range(8): bm.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("pull"); bm.to_mesh(me); bm.free(); o = add("pull", me, "metal-nickel"); smooth(o, 50)
    feet = [box("foot", (s * w * 0.93 - 0.003, y - 0.0062, z - 0.0026), (s * w * 0.93 + 0.003, y + 0.0002, z + 0.0026), "metal-nickel", bevel=0.0008) for s in (-1, 1)]
    for q in (o, *feet): world_uv(q)
    return [o, *feet]


def drawer(name, z0, z1, seed):
    x = X - 0.024; d = [part((-x, FY - 0.003, z0), (x, FY + 0.016, z1), "x", seed, bevel=0.0018)]; yb = BY - 0.04; xi = x - 0.008; top = z1 - 0.03
    for s in (-1, 1): d.append(part((min(s * xi, s * (xi - 0.012)), FY + 0.0155, z0 + 0.012), (max(s * xi, s * (xi - 0.012)), yb, top), "y", seed + 5 + s, IN, 0.0008))
    d += [part((-xi + 0.0115, yb - 0.012, z0 + 0.012), (xi - 0.0115, yb, top), "x", seed + 9, IN, 0.0008), part((-xi + 0.0115, FY + 0.0155, z0 + 0.014), (xi - 0.0115, yb - 0.0115, z0 + 0.02), "y", seed + 11, IN, 0)]
    o = join(name, d + pull((z0 + z1) / 2 + 0.004, FY - 0.003)); o["role"] = "dynamic"; c = Vector((0, FY, (z0 + z1) / 2)); o.data.transform(Matrix.Translation(-c)); o.location = c


def build():
    body = [part((-W / 2, F, H - 0.022), (W / 2, B, H), "x", 1, bevel=0.0028)]
    for sx in (-1, 1):
        for y0, y1, sy in ((FY, FY + 0.034, -1), (BY - 0.034, BY, 1)):
            a, b = sorted((sx * X, sx * (X - 0.0225))); leg = part((a, y0, 0), (b, y1, H - 0.0215), "z", 20 + sx + 3 * sy); bm = bmesh.new(); bm.from_mesh(leg.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0.088), plane_no=(0, 0, 1)); bm.to_mesh(leg.data); bm.free()
            for v in leg.data.vertices:                        # tapers below the body on the inner sides
                k = max(0.0, 1 - v.co.z / 0.088)
                if v.co.x * sx < X - 0.011: v.co.x += sx * 0.005 * k
                if (v.co.y - (y0 + y1) / 2) * sy < 0: v.co.y += sy * 0.013 * k
            harden(leg); body.append(leg)
        a, b = sorted((sx * (X - 0.003), sx * (X - 0.016))); body.append(part((a, FY + 0.0335, 0.088), (b, BY - 0.0335, H - 0.0215), "y", 30 + sx, bevel=0))
    x = X - 0.022
    for z0, z1, s in ((H - 0.034, H - 0.0215, 41), (0.2945, 0.3125, 42), (0.088, 0.1125, 43)): body.append(part((-x, FY + 0.001, z0), (x, FY + 0.022, z1), "x", s))
    body += [part((-x, BY - 0.012, 0.088), (x, BY - 0.004, H - 0.0215), "z", 50, bevel=0), part((-x, FY + 0.02, 0.09), (x, BY - 0.011, 0.098), "x", 51, bevel=0)]
    join("body", body)
    drawer("drawer-top", 0.3145, 0.494, 60); drawer("drawer-bottom", 0.1145, 0.2925, 80)
