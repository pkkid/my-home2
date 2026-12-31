"""The white roof window over the primary bath, and the register in the front wall of its shaft.
Made level with the house: the roof slope is built in, so it is placed without any tilt. Origin: middle of the opening, on the roof surface."""
from openkit import *

W, D, SLOPE, FRAME, MAT, IN = 0.57, 0.85, 0.3309, 0.060, "metal-aluminum-satin", "paint-trim-white"       # opening along x and y, fall of the roof toward the back, width of the frame seen from below
COS = 1 / math.sqrt(1 + SLOPE * SLOPE); THROUGH = 0.090


def tilted(name, walk, mat, w=W, d=D, angle=40):
    """Like ring(), lying on the roof. walk: (inset, height square to the roof), from the outer edge over the room side."""
    f = lambda i: [(x, y * 1.0) for x, y in ((-w / 2 + i, d / 2 - i * COS), (w / 2 - i, d / 2 - i * COS), (w / 2 - i, -d / 2 + i * COS), (-w / 2 + i, -d / 2 + i * COS))]
    bm = bmesh.new(); loops = [[bm.verts.new((x, y, -SLOPE * y + h / COS)) for x, y in f(i)] for i, h in walk]
    for a, b in zip(loops, loops[1:]):
        for k in range(4): j = (k + 1) % 4; bm.faces.new((a[k], a[j], b[j], b[k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); world_uv(o); harden(o, angle); return o


def build():
    F = FRAME; low = -THROUGH; g = 0.030                  # the glass lies a little above the roof
    a = tilted("frame-in", soft([(0, low), (F * 0.45, low), (F * 0.45 + 0.004, low + 0.012), (F - 0.010, low + 0.012), (F - 0.006, low + 0.018), (F, low + 0.022), (F, g)], 0.003), IN)
    if material_spec_turn(IN):                           # wood runs along each of the four pieces
        uv = a.data.uv_layers[0]; su, sv = size_of(IN)
        for p in a.data.polygons:
            c = p.center; along = abs(c.x) / W < abs(c.y) / D
            for l in p.loop_indices: v = a.data.vertices[a.data.loops[l].vertex_index].co; u, q = (v.x, v.y / COS + v.z * 0.3) if along else (v.y / COS, v.x + v.z * 0.3); uv.data[l].uv = (u / su + (0.37 if c.x + c.y > 0 else 0.0), q / sv + (0.21 if along else 0.63))
    tilted("frame-out", soft([(F, g), (F, g + 0.006), (F - 0.020, g + 0.024), (-0.012, g + 0.030), (-0.022, g + 0.024), (-0.022, 0.012), (-0.120, 0.008), (-0.120, 0.0)], 0.003), MAT)
    bm = bmesh.new(); x, y = W / 2 - F + 0.004, D / 2 - (F - 0.004) * COS; bm.faces.new([bm.verts.new((px, py, -SLOPE * py + g / COS)) for px, py in ((-x, y), (x, y), (x, -y), (-x, -y))]); me = bpy.data.meshes.new("pane"); bm.to_mesh(me); bm.free(); o = add("pane", me, "glass-clear", role="glass"); o.visible_shadow = False
    # the white air register in the front wall of the shaft, louvers in two groups
    y, z = -0.6645, -0.2100; w, h = 0.305, 0.150; q = lambda i: [(w / 2 - i, z - h / 2 + i), (-w / 2 + i, z - h / 2 + i), (-w / 2 + i, z + h / 2 - i), (w / 2 - i, z + h / 2 - i)]
    parts = [ring("r", q, soft([(0, y), (0, y + 0.004), (0.012, y + 0.007), (0.024, y + 0.006), (0.024, y - 0.004)], 0.0015), "enamel-white-warm", role="dynamic")]
    bm = bmesh.new(); bm.faces.new([bm.verts.new((px, y + 0.0004, pz)) for px, pz in q(0.022)]); me = bpy.data.meshes.new("r"); bm.to_mesh(me); bm.free(); add("register-dark", me, "backing-black", role="dynamic")
    for k in range(-11, 12):
        if k: b = box("r", (-0.0065, -0.0006, z - h / 2 + 0.024), (0.0065, 0.0006, z + h / 2 - 0.024), "enamel-white-warm", bevel=0, role="dynamic"); b.rotation_euler = (0, 0, math.radians(38 if k > 0 else -38)); b.location = (k * 0.0108, y + 0.0050, 0); parts.append(b)
    parts += [box("r", (-0.008, y + 0.001, z - h / 2 + 0.022), (0.008, y + 0.0062, z + h / 2 - 0.022), "enamel-white-warm", bevel=0.001, role="dynamic")]
    for s in (-1, 1): parts.append(spun([(0, 0.0022), (0.0030, 0.0018), (0.0038, 0)], s * (w / 2 - 0.010), y + 0.0066, z, 1, "enamel-white-warm", 10))
    join("register", parts)
    finish()


def material_spec_turn(m): return m.startswith(("wood", "timber"))
def size_of(m):
    from bl.common import material_spec
    return material_spec(m)["size_m"]
