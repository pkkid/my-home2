"""Air registers, hatches, and wall controls. Ceiling pieces hang below z=0; wall pieces stand in front of y=0 with their origin in the middle of the back."""
import sys
from bl.common import *
from hallkit import *

PAINT, DARK = "paint-trim-white", "plastic-black-matte"


def down(objs):
    """Turns a wall piece so that it hangs under a ceiling: its front looks down, its top points to -y."""
    for o in objs: o.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    return objs


def edge(hw, hd, inset, mat, z=(0.0, -0.0025, -0.0085, -0.0090), soft=0.004):
    """The stamped frame of a register: flares out to the ceiling, then turns up into the opening."""
    a, b, c, d = z; return hoop("frame", [(0, a), (0, b), (0.0012, b - 0.0012), (soft + 0.004, c), (soft + 0.007, d), (inset - 0.0018, d), (inset, d + 0.0014), (inset, -0.0012), (inset - 0.0010, -0.0012), (inset - 0.0010, -0.0012 + 0.0012)], hw, hd, 0.0025, mat, corner=2, angle=28)


def four_way(w, d, rings=3, mat=PAINT):
    """Nested sloping blades around a flat middle, and a thin rib across each side."""
    hw, hd, inset = w / 2, d / 2, 0.026; parts = [edge(hw, hd, inset, mat), box("dark", (-hw + 0.02, -hd + 0.02, -0.0011), (hw - 0.02, hd - 0.02, -0.0005), DARK, 0)]; ow, od = hw - inset, hd - inset; core = 0.27 * min(ow, od) + 0.004; cw, cd = max(core, ow - (min(ow, od) - core)), max(core, od - (min(ow, od) - core)); steps = rings + 0.35
    for k in range(rings):
        t = (k + 0.62) / steps; a, b = ow + (cw - ow) * t, od + (cd - od) * t; lean = min(0.0120, (min(ow, od) - core) / steps * 0.86); zb, zt = -0.0170 - 0.0008 * k, -0.0030
        parts.append(hoop("blade", [(0, zb), (0.0004, zb - 0.0005), (0.0014, zb - 0.0002), (lean + 0.0012, zt), (lean, zt)], a, b, 0.0010, mat, corner=1, angle=40))
    zc = -0.0186; parts.append(prism("middle", [(zc, cw - 0.0010, cd - 0.0010, 0.0014), (zc + 0.0004, cw - 0.0002, cd - 0.0002, 0.0016), (zc + 0.0014, cw, cd, 0.0016), (-0.0040, max(cw - 0.011, 0.004), max(cd - 0.011, 0.004), 0.0012)], mat, corner=2))
    for s in (1, -1): parts += [box("rib", (min(s * (cw - 0.004), s * ow), -0.0008, -0.0158), (max(s * (cw - 0.004), s * ow), 0.0008, -0.0040), mat, 0), box("rib", (-0.0008, min(s * (cd - 0.004), s * od), -0.0158), (0.0008, max(s * (cd - 0.004), s * od), -0.0040), mat, 0)]
    for s in (1, -1): parts += screw((s * (hw - 0.0150), 0, -0.0090), (0, 0, -1), 0.0032, mat, turn=0.5 * s, high=0.0010, role="shell")
    fuse("register", parts)


def two_panel(w, d, mat="metal-paint-gray"):
    """Two fields of straight blades with a bar between them."""
    hw, hd, inset = w / 2, d / 2, 0.021; ow, od = hw - inset, hd - inset; parts = [edge(hw, hd, inset, mat), box("dark", (-hw + 0.015, -hd + 0.015, -0.0011), (hw - 0.015, hd - 0.015, -0.0005), DARK, 0), box("bar", (-0.0065, -od - 0.001, -0.0092), (0.0065, od + 0.001, -0.0015), mat, 0.0008)]; n = round(2 * od / 0.0125)
    for s in (1, -1):
        for i in range(n): y = -od + (i + 0.5) * 2 * od / n; parts.append(ribbon("blade", [(s * (ow / 2 + 0.003), y - 0.0050, -0.0024), (s * (ow / 2 + 0.003), y - 0.0008, -0.0056), (s * (ow / 2 + 0.003), y + 0.0040, -0.0094)], ow - 0.005, 0.0010, "plastic-charcoal-shell", bevel=0.0003))
    for s in (1, -1): parts += screw((0, s * (hd - 0.0125), -0.0090), (0, 0, -1), 0.0032, mat, turn=0.7 * s, high=0.0010, role="shell")
    fuse("register", parts)


def wall_slots(w=0.33, h=0.20):
    """A stamped wall register: two rows of upright curved slots, a lever at the right, and two screws."""
    f = -0.0078; o = prism("plate", [(0, w / 2, h / 2, 0.0015), (0.0020, w / 2, h / 2, 0.0015), (0.0066, w / 2 - 0.0050, h / 2 - 0.0050, 0.0015), (0.0076, w / 2 - 0.0066, h / 2 - 0.0066, 0.0015), (-f, w / 2 - 0.0082, h / 2 - 0.0082, 0.0015)], PAINT, wall=True, corner=2); parts = [o]; zl, zh, pitch, N = -0.056, 0.060, 0.0098, 11; cuts = []
    for x0 in (-0.1185, 0.0085): cuts.append((x0, zl, x0 + N * pitch - 0.0030, zh))
    for a, b, c, d in cuts: cut(o, (a, -0.03, b), (c, -0.0006, d))
    cut(o, (0.1335, -0.03, -0.022), (0.1375, -0.0006, 0.026))
    if o.data.has_custom_normals:
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.mesh.customdata_custom_splitnormals_clear()
    harden(o, 20); world_uv(o)
    for a, b, c, d in cuts:
        parts.append(box("dark", (a - 0.001, -0.0010, b - 0.001), (c + 0.001, -0.0006, d + 0.001), DARK, 0))
        for i in range(N):                              # each fin is flat in front, then curls back into the wall on its left, with a rounded top
            x = a + i * pitch + 0.0068; rows = []
            for k in range(9):
                t = k / 8; z = b - 0.0002 + (d - b + 0.0004) * t; e = max(0.0, (t - 0.86) / 0.14); g = 1 - 0.75 * e ** 2; rows.append([(x - 0.0058 * g, -0.0014 - 0.0060 * e ** 2, z), (x - 0.0045 * g, f + 0.0030 * g, z), (x - 0.0024 * g, f + 0.0009 * g, z), (x, f, z)] + ([(x + 0.0030, f, z)] if i < N - 1 else [(x + 0.0002, f, z)]))
            parts.append(sheet("fin", rows, PAINT, thick=0.0007, angle=40))
    parts += [box("dark", (0.1325, -0.0010, -0.023), (0.1385, -0.0006, 0.027), DARK, 0), box("lever", (0.1342, -0.0100, -0.004), (0.1368, -0.0030, 0.007), PAINT, 0.0006)]
    for s in (1, -1): parts += screw((s * 0.1490, f, 0.004), (0, -1, 0), 0.0036, "metal-nickel-brushed", turn=0.8 * s, cross=True, high=0.0014, role="shell")
    fuse("register", parts)


def hatch(w, d, panel, trim=0.057, thick=0.018, pull=False, wood=False):
    """An attic hatch: a panel in the ceiling with a mitred casing around it."""
    t, k = thick, trim; frame = mitred("trim", [(0, 0), (0, t * 0.62), (0.0016, t * 0.74), (0.0050, t * 0.80), (0.0080, t * 0.98), (0.0100, t), (k - 0.0130, t * 0.80), (k - 0.0100, t * 0.62), (k - 0.0020, t * 0.55), (k, t * 0.46), (k, 0)], w / 2, d / 2, PAINT, angle=28); down([frame]); gap = 0.0025; a, b = w / 2 - k, d / 2 - k
    parts = [box("dark", (-a - 0.004, -b - 0.004, -0.0009), (a + 0.004, b + 0.004, -0.0003), DARK, 0)]; p = box("panel", (-a + gap, -b + gap, -0.0050), (a - gap, b - gap, -0.0007), panel, 0.0008); world_uv(p); parts.append(p)
    if wood: grain(p, "x", 4)
    if pull: q = place(turned("pull", [(0.0118, 0.0), (0.0118, 0.0009), (0.0104, 0.0014), (0.0086, 0.0006), (0.0084, 0.0002)], PAINT, segments=24), (0, -b + 0.075, -0.0050), (0, 0, -1)); parts += [q, place(lathe("hole", [(0.0088, 0.0002), (0.0, 0.00025)], DARK, segments=24), (0, -b + 0.075, -0.0050), (0, 0, -1))]
    fuse("hatch", parts + [frame])


def squircle(s, y, e, n=48): return [(math.copysign(abs(math.cos(a)) ** (2 / e), math.cos(a)) * s, y, math.copysign(abs(math.sin(a)) ** (2 / e), math.sin(a)) * s) for a in (2 * math.pi * (i + 0.5) / n for i in range(n))]


def display(half, y, mat, x=0.0, z=0.0, hz=None):
    """A flat screen of its own, texture from 0 to 1."""
    hz = hz or half; me = bpy.data.meshes.new("display"); me.from_pydata([(x - half, y, z - hz), (x + half, y, z - hz), (x + half, y, z + hz), (x - half, y, z + hz)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    return add("display", me, mat, role="shell")


def dome_control(e, screen, shown, half=0.055, depth=0.025):
    """A smart thermostat: one piece of black glass with a rounded edge, on a thin base."""
    s, d = half, depth; bm = bmesh.new(); L = [[bm.verts.new(p) for p in squircle(a, y, e)] for a, y in ((s - 0.0050, -0.0030), (s - 0.0014, -0.0034), (s - 0.0002, -0.0052), (s, -0.0080), (s, -d + 0.0088), (s - 0.0006, -d + 0.0058), (s - 0.0022, -d + 0.0032), (s - 0.0050, -d + 0.0013), (s - 0.0088, -d + 0.0004), (s - 0.0130, -d + 0.0001), (s - 0.018, -d))]; n = len(L[0])
    for a, b in zip(L, L[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(L[-1]); o = finish("thermostat", bm, "screen-black-gloss", "shell", 50, hard=False); world_uv(o); base = prism("base", [(0, s * 0.80, s * 0.80, s * 0.3), (0.0042, s * 0.80, s * 0.80, s * 0.3)], "plastic-black-satin", wall=True, corner=5); fuse("thermostat", [o, base]); display(shown, -d - 0.00012, screen)


def white_control(w, h, d, lcd, buttons, r=0.007):
    """A plain white wall control with a dark blank display. lcd: (x, z, half width, half height). buttons: (x, z, half width, half height, marked)."""
    a, b = w / 2, h / 2; parts = [prism("back", [(0, a - 0.003, b - 0.003, r - 0.002), (0.0034, a - 0.003, b - 0.003, r - 0.002)], "plastic-black-matte", wall=True, corner=3)]; body = prism("body", [(0.0030, a - 0.0008, b - 0.0008, r), (0.0040, a, b, r), (d - 0.0045, a - 0.0006, b - 0.0006, r), (d - 0.0018, a - 0.0016, b - 0.0016, r), (d - 0.0005, a - 0.0036, b - 0.0036, r - 0.001), (d, a - 0.0062, b - 0.0062, r - 0.002)], "plastic-white", wall=True, corner=4); x, z, p, q = lcd; cut(body, (x - p, -d - 0.01, z - q), (x + p, -d + 0.0016, z + q))
    if body.data.has_custom_normals:
        with bpy.context.temp_override(object=body, active_object=body): bpy.ops.mesh.customdata_custom_splitnormals_clear()
    harden(body, 24); world_uv(body); parts.append(body)
    for bx, bz, hw, hh, mark in buttons:
        k = prism("button", [(d - 0.0004, hw, hh, 0.0015), (d + 0.0004, hw, hh, 0.0015), (d + 0.0008, hw - 0.0005, hh - 0.0005, 0.0012)], "plastic-white", wall=True, corner=2, center=(bx, bz)); parts.append(k)
        if mark: parts.append(box("mark", (bx - hw * 0.42, -d - 0.00086, bz - 0.0005), (bx + hw * 0.42, -d - 0.0004, bz + 0.0005), "plastic-silver-gray", 0))
        if mark == 2: parts.append(box("mark", (bx - 0.0005, -d - 0.00086, bz - hw * 0.42), (bx + 0.0005, -d - 0.0004, bz + hw * 0.42), "plastic-silver-gray", 0))
    fuse("control", parts); display(p - 0.0002, -d + 0.0014, "lcd-green-dark", x, z, q - 0.0002)
