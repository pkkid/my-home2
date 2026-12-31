"""Food for the grill and the fire pit, and what it comes in. Everything flat that is carried has a 24 mm thick right edge, where assets/hand-edge holds it."""
import math, random, sys
import bmesh
from bl.common import *
from mathutils import noise
from tablekit import *
PLACE = {"buns": (0, 0, 0.20, 0.12), "cheese": (0.20, 0, 0.10, 0.10), "patties": (0.30, 0, 0.10, 0.10), "marshmallows": (0, 0.13, 0.18, 0.12), "graham": (0.19, 0.13, 0.20, 0.13), "graham-side": (0.19, 0.265, 0.20, 0.045), "chocolate": (0, 0.265, 0.15, 0.062)}


def picture(name, corners, nx=1, ny=1, bend=None):
    """One of the printed labels on a flat or bent patch. corners: lower left, lower right, upper right, upper left."""
    x, y, w, h = PLACE[name]; a, b, c, d = (Vector(p) for p in corners); V, U = [], []
    for j in range(ny + 1):
        for i in range(nx + 1): u, v = i / nx, j / ny; p = a.lerp(b, u).lerp(d.lerp(c, u), v); V.append(bend(p) if bend else p); U.append(((x + u * w) / 0.4, (y + v * h) / 0.4))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], [(k, k + 1, k + nx + 2, k + nx + 1) for j in range(ny) for k in range(j * (nx + 1), j * (nx + 1) + nx)]); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: uv.data[l.index].uv = U[l.vertex_index]
    o = add(name, me, "label-cookout", role="dynamic"); smooth(o, 60); return o


def lumpy(o, amount, size, seed=0):
    for v in o.data.vertices: q = v.co / size + Vector((seed * 7.1, seed * 3.3, 0)); v.co += v.co.normalized() * amount * noise.noise(q)
    return o


def move_(o, at=(0, 0, 0), z=0.0, x=0.0, y=0.0): o.data.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")); return o


def crust_uv(o, z0, z1):
    """u once around, v from the pale underside to the brown top."""
    uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    for p in o.data.polygons:
        a0 = math.atan2(p.center.y, p.center.x)
        for l in p.loop_indices: v = o.data.vertices[o.data.loops[l].vertex_index].co; a = math.atan2(v.y, v.x) if math.hypot(v.x, v.y) > 1e-5 else a0; a = a0 + (a - a0 + math.pi) % math.tau - math.pi; uv.data[l].uv = (a / math.tau * 2, min(0.985, 0.02 + 0.96 * (v.z - z0) / (z1 - z0)))
    return o


def flat_uv(o, size=0.1):
    uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops: v = o.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (v.x / size, (v.y + v.z) / size)
    return o


def bun_low(r=0.0495, h=0.014, z=0.0, seg=36):
    o = lathe("bun", [(0, z), (r - 0.008, z), (r - 0.002, z + 0.003), (r, z + 0.008), (r - 0.001, z + h)], "food-bun-crust", segments=seg, role="dynamic"); crust_uv(o, z - 0.006, z + h * 3.2); smooth(o, 80)
    c = lathe("cut", [(r - 0.001, z + h), (0, z + h + 0.0006)], "food-bun-crumb", segments=seg, role="dynamic"); flat_uv(c); return fuse("bun-low", [o, c])


def bun_top(r=0.0498, h=0.030, z=0.0, seg=36, seeds=True):
    dome = [(r - 0.001, z), (r, z + h * 0.14), (r * 0.985, z + h * 0.32), (r * 0.92, z + h * 0.56), (r * 0.78, z + h * 0.77), (r * 0.56, z + h * 0.91), (r * 0.30, z + h * 0.98), (0, z + h)]; o = lathe("bun", dome, "food-bun-crust", segments=seg, role="dynamic"); crust_uv(o, z - h * 0.35, z + h * 0.96); lumpy(o, 0.0011, 0.04, 2); smooth(o, 80)
    c = lathe("cut", [(0, z - 0.0004), (r - 0.001, z)], "food-bun-crumb", segments=seg, role="dynamic"); flat_uv(c); parts = [o, c]
    if seeds:
        R = random.Random(5)
        bpy.context.view_layer.update()
        for k in range(54):
            q = math.sqrt(R.random()) * r * 0.80; a = R.uniform(0, math.tau); hit, spot, _, _ = o.ray_cast(Vector((q * math.cos(a), q * math.sin(a), z + 2 * h)), Vector((0, 0, -1))); zz = spot.z + 0.0002; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0011); s = bpy.context.object; me = s.data; bpy.data.objects.remove(s); me.transform(Matrix.Translation((q * math.cos(a), q * math.sin(a), zz)) @ Matrix.Rotation(R.uniform(0, 6), 4, "Z") @ Matrix.Diagonal((1.45, 0.85, 0.5, 1))); parts.append(add("seed", me, "paper-cover-cream", role="dynamic")); world_uv(parts[-1]); smooth(parts[-1], 80)
    return fuse("bun-top", parts)


def patty(name, mat, r=0.0515, h=0.0155, z=0.0, seed=1, seg=40):
    P = [(0, z), (r * 0.55, z + 0.0002), (r - 0.0050, z + 0.0004), (r - 0.0012, z + 0.0030), (r, z + h * 0.5), (r - 0.0012, z + h - 0.0030), (r - 0.0050, z + h - 0.0004), (r * 0.55, z + h), (0, z + h)]; o = lathe(name, P, mat, segments=seg, role="dynamic")
    for v in o.data.vertices:
        q = Vector((v.co.x, v.co.y, v.co.z * 1.5)) * 70; e = math.hypot(v.co.x, v.co.y) / r; k = 1 + 0.035 * noise.noise(Vector((v.co.x, v.co.y, 0)) * 45 + Vector((seed, 0, 0))) * e + 0.02 * noise.noise(q) * e; v.co.x *= k; v.co.y *= k; v.co.z += 0.0006 * noise.noise(q * 1.7)
    world_uv(o); smooth(o, 80); return o


def cheese(name, z, melt, s=0.089):
    """A slice, flat, or soft and hanging over the edge of the patty below it."""
    n = 18; V, F = [], []; t = 0.0026
    for side in (1, 0):
        for j in range(n + 1):
            for i in range(n + 1):
                x, y = (i / n - 0.5) * s, (j / n - 0.5) * s; c = 0.92 if max(abs(i / n - 0.5), abs(j / n - 0.5)) > 0.49 and abs(abs(i / n - 0.5) - abs(j / n - 0.5)) < 0.03 else 1; x *= c; y *= c; q = math.hypot(x, y); over = max(0, q - 0.0475); d = 0
                if melt: d = -min(0.0125, over * 1.15 + over * over * 28) * (1 + 0.12 * noise.noise(Vector((x * 60, y * 60, 1)))); k = (0.0475 + over * 0.42) / q if over > 0 else 1; x *= k; y *= k; d += 0.0004 * noise.noise(Vector((x * 90, y * 90, 4)))
                V.append((x, y, z + d + side * t))
    m = (n + 1) ** 2
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; F += [(a, a + 1, a + n + 2, a + n + 1), (m + a, m + a + n + 1, m + a + n + 2, m + a + 1)]
    rim = [i for i in range(n + 1)] + [j * (n + 1) + n for j in range(1, n + 1)] + [n * (n + 1) + i for i in range(n - 1, -1, -1)] + [j * (n + 1) for j in range(n - 1, 0, -1)]
    F += [(a, m + a, m + b, b) for a, b in zip(rim, rim[1:] + rim[:1])]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = add(name, me, "food-cheese-american", role="dynamic"); world_uv(o); smooth(o, 50); return o


def bite(o, balls, inner=None):
    """Takes bites out of a shape. What becomes visible gets the look of the inside."""
    wide = max(math.hypot(v.co.x, v.co.y) for v in o.data.vertices); bpy.ops.object.select_all(action="DESELECT"); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()      # a closed shape, or the bite goes wrong
    for at, r in balls:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=at); s = bpy.context.object; lumpy(s, r * 0.09, r * 0.42, at[0] * 50); s.data.materials.append(material(inner or o.data.materials[0].name)); s["role"] = "dynamic"; world_uv(s)
        m = o.modifiers.new("bite", "BOOLEAN"); m.object = s; m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.material_mode = "TRANSFER"; m.use_self = True; m.use_hole_tolerant = True; apply(o); bpy.data.objects.remove(s)
    out = max(math.hypot(v.co.x, v.co.y) for v in o.data.vertices); print(f"bite of {o.name}: {wide:.4f} to {out:.4f}")
    if out > wide + 0.0005: print(f"PROBLEM the bite left a piece of its ball at {o.name}")
    o["role"] = "dynamic"; return o


def marshmallow(name, mat, r=0.0155, h=0.029, seed=1, swell=0.0, z=0.0):
    P = [(0, 0), (r * 0.72, 0.0002), (r * 0.93, 0.0016), (r, 0.0050), (r * (1.01 + swell), h * 0.5), (r, h - 0.0050), (r * 0.93, h - 0.0016), (r * 0.72, h - 0.0002), (0, h)]; o = lathe(name, P, mat, segments=26, role="dynamic")
    for v in o.data.vertices: q = 1 + 0.05 * noise.noise(Vector((v.co.x, v.co.y, v.co.z)) * 60 + Vector((seed * 5, 0, 0))); v.co.x *= q; v.co.y *= q; v.co.z += z
    world_uv(o); smooth(o, 80); return o


def cracker(name, z, h=0.0055, s=0.066):
    o = box(name, (-s / 2, -s / 2, z), (s / 2, s / 2, z + h), "food-graham", bevel=0.0012, role="dynamic"); uv = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops: v = o.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (v.x / s + 0.5, (v.y + (v.z - z) * 0.5) / s + 0.5)
    return o


HANDLE = 0.0033
def stick(z=0.0, long=0.655, back=0.150):
    """The skewer: a slim wooden handle that fits the hand that holds darts, and a steel rod. Its point is far ahead, along +Y."""
    a = tube("s", [Vector((0, -back, z)), Vector((0, -back * 0.5, z)), Vector((0, 0.020, z))], [HANDLE] * 3, "wood-maple", segments=12, role="dynamic"); b = rod("s", [(0, 0.016, z), (0, 0.022, z), (0, long - 0.006, z), (0, long, z)], [0.0016, 0.0016, 0.0016, 0.0003], "steel-brushed", segments=8, role="dynamic"); c = rod("s", [(0, 0.010, z), (0, 0.0215, z)], [HANDLE + 0.0004] * 2, "metal-chrome-brushed", segments=14, role="dynamic"); return [a, b, c]
