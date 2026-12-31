"""The front door leaf of the real house: oval leaded window in a raised frame, two small panels below.
Slate outside, white inside, black lever. The foyer uses two, with handles only on the leaf that opens first."""
import math
import bmesh, bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
from bl.common import add, box, harden, join, lathe, tube

BEAD = [(0, 0), (0.006, -0.0045), (0.011, -0.0045), (0.019, 0.0035), (0.026, 0.0035), (0.034, 0)]          # inset from the outline, height
PANEL = [(0, 0), (0.007, -0.0055), (0.012, -0.0055), (0.040, 0.0005), (0.046, 0.0005)]
RING = [(0, 0), (0.002, 0.007), (0.007, 0.0115), (0.014, 0.0125), (0.022, 0.010), (0.029, 0.004), (0.034, -0.013)]


def rect(x0, z0, x1, z1):
    return lambda i: [(x0 + i, z0 + i), (x1 - i, z0 + i), (x1 - i, z1 - i), (x0 + i, z1 - i)]


def oval(cx, cz, rx, rz, n=96):
    return lambda i: [(cx + (rx - i) * math.cos(k * 2 * math.pi / n), cz + (rz - i) * math.sin(k * 2 * math.pi / n)) for k in range(n)]


def oval_leaf(name, w, h, t, latch="right", handle=True):
    """Seen from outside, hinge edge at x=0. Outer face at y=0, inner face at y=t. Returns the leaf with its parts attached."""
    cx, cz, rx, rz = w / 2, 0.595 * h, 0.232 * w, 0.251 * h
    frame, window = rect(0.135 * w, 0.29 * h, 0.865 * w, 0.905 * h), oval(cx, cz, rx, rz)
    low = [rect(0.135 * w, 0.085 * h, 0.415 * w, 0.232 * h), rect(0.585 * w, 0.085 * h, 0.865 * w, 0.232 * h)]

    def face(part, y, out, mat, parent):
        bm = bmesh.new(); at = lambda p, d: bm.verts.new((p[0], y + out * d, p[1]))
        def tri(vs):
            f = bm.faces.new(vs); f.normal_update()
            if f.normal.y * out < 0: f.normal_flip()
        def relief(shape, profile):
            loops = [[at(p, d) for p in shape(i)] for i, d in profile]
            for a, b in zip(loops, loops[1:]):
                for k in range(len(a)): tri((a[k], a[k - 1], b[k - 1], b[k]))
            return loops[0], loops[-1]
        def fill(*loops):
            flat = [v for l in loops for v in l]
            for a, b, c in tessellate_polygon([[v.co for v in l] for l in loops]): tri((flat[a], flat[b], flat[c]))
        _, edge = relief(rect(0, 0, w, h), [(0, -0.002), (0.002, 0)])
        bead, inner = relief(frame, BEAD); ring, _ = relief(window, RING); fill(inner, ring)
        panels = [relief(p, PANEL) for p in low]
        for _, middle in panels: fill(middle)
        fill(edge, bead, *[p[0] for p in panels])
        me = bpy.data.meshes.new(part); bm.to_mesh(me); bm.free()
        o = add(part, me, mat, role="dynamic", parent=parent); harden(o, 40); return o

    leaf = face(name, 0, -1, "paint-door-slate", None)
    face(f"{name}-inside", t, 1, "paint-door-white", leaf)
    bm = bmesh.new(); a, b = ([bm.verts.new((x, y, z)) for x, z in rect(0, 0, w, h)(0)] for y in (0.002, t - 0.002))
    for k in range(4): bm.faces.new((a[k], a[k - 1], b[k - 1], b[k]))
    me = bpy.data.meshes.new(f"{name}-edge"); bm.to_mesh(me); bm.free(); add(me.name, me, "paint-door-white", role="dynamic", parent=leaf)

    # Leaded glass: one clear pane with brass strips on both sides.
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, t / 2, z)) for x, z in window(0.033)])
    me = bpy.data.meshes.new(f"{name}-glass"); bm.to_mesh(me); bm.free(); add(me.name, me, "glass-clear", role="glass", parent=leaf)
    gx, gz = rx - 0.034, rz - 0.034
    arc = lambda ax, az, a0, a1, n=48: [(ax * math.cos(a0 + (a1 - a0) * k / n), az * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    def lens(r0, r1, half, turn, n=10):
        c, s = math.cos(turn), math.sin(turn); side = [(r0 + (r1 - r0) * k / n, half * math.sin(math.pi * k / n)) for k in range(n + 1)]
        return [(x * c - y * s, x * s + y * c) for x, y in side + [(x, -y) for x, y in side[-2:0:-1]]]
    lines = [(arc(gx - 0.022, gz - 0.022, 0, 2 * math.pi, 80)[:-1], True)]
    span = lambda z: (gx + 0.001) * math.sqrt(max(0, 1 - (z / (gz + 0.001)) ** 2))
    lines += [([(-span(z * gz), z * gz), (span(z * gz), z * gz)], False) for z in (-0.55, 0.55)]
    lines += [([(-span(0), 0), (-0.062, 0)], False), ([(0.062, 0), (span(0), 0)], False)]
    lines += [(lens(-gz + 0.022, gz - 0.022, 0.088, math.pi / 2, 28), True)]                       # long pointed shape down the middle
    lines += [(lens(0.012, 0.075 if k % 2 else 0.105, 0.017, k * math.pi / 4 + math.pi / 2), True) for k in range(8)]
    lines += [(lens(s * 0.66 * gz, s * 0.84 * gz, 0.016, math.pi / 2), True) for s in (-1, 1)]
    lines += [(arc(0.012, 0.012, 0, 2 * math.pi, 16)[:-1], True)]
    bm = bmesh.new()
    for pts, closed in lines: came(bm, [(cx + x, cz + z) for x, z in pts], closed, t / 2)
    me = bpy.data.meshes.new(f"{name}-lead"); bm.to_mesh(me); bm.free(); add(me.name, me, "metal-brass", role="dynamic", parent=leaf)

    if handle:
        x, s = (w - 0.065, -1) if latch == "right" else (0.065, 1)
        for y, out in ((0, -1), (t, 1)):
            parts = [turned([(0, 0.013), (0.022, 0.013), (0.030, 0.009), (0.033, 0.003), (0.033, 0)], x, y, 0.93, out),
                     turned([(0, 0.052), (0.009, 0.052), (0.011, 0.047), (0.011, 0.010)], x, y, 0.93, out),
                     tube("lever", [Vector((x + s * u, y + out * (0.045 + b), 0.93 + v)) for u, v, b in ((-0.006, 0, 0), (0.02, 0.001, 0.001), (0.05, 0.004, 0.002), (0.08, 0.002, 0), (0.105, -0.005, -0.004), (0.122, -0.004, -0.007))],
                          [0.0095, 0.0095, 0.008, 0.0072, 0.0068, 0.005], "metal-black", role="dynamic"),
                     turned([(0, 0.016), (0.019, 0.016), (0.024, 0.012), (0.028, 0.004), (0.028, 0)], x, y, 1.09, out)]
            if out > 0: parts.append(box("turn", (x - 0.005, y + 0.014, 1.071), (x + 0.005, y + 0.032, 1.109), "metal-black", bevel=0.003, role="dynamic"))
            join(f"handle-{'in' if out > 0 else 'out'}-{name}", parts).parent = leaf
    return leaf


def panel_door(name, w, h, t=0.035, mat="paint-door-white", columns=2, handle="metal-black", latch="right"):
    """A white molded interior door, hinge edge at x=0, seen from its front face at y=0. Six panels, or three in a narrow one."""
    leaf = None; rail, stile = 0.115 * min(1, w / 0.6), 0.112 * min(1, w / 0.6); xs = [(stile, w - stile)] if columns == 1 else [(stile, w / 2 - stile * 0.45), (w / 2 + stile * 0.45, w - stile)]
    zs = [(0.235, 0.235 + 0.30 * h), (0.235 + 0.30 * h + 0.20, 0.235 + 0.60 * h + 0.12), (0.235 + 0.60 * h + 0.12 + rail * 0.9, h - rail)]
    for part, y, out in ((name, 0.0, -1), (f"{name}-inside", t, 1)):
        bm = bmesh.new(); at = lambda p, d: bm.verts.new((p[0], y + out * d, p[1]))
        def tri(vs):
            f = bm.faces.new(vs); f.normal_update()
            if f.normal.y * out < 0: f.normal_flip()
        def relief(shape, profile):
            loops = [[at(p, d) for p in shape(i)] for i, d in profile]
            for a, b in zip(loops, loops[1:]):
                for k in range(len(a)): tri((a[k], a[k - 1], b[k - 1], b[k]))
            return loops[0], loops[-1]
        def fill(*loops):
            flat = [v for l in loops for v in l]
            for a, b, c in tessellate_polygon([[v.co for v in l] for l in loops]): tri((flat[a], flat[b], flat[c]))
        _, edge = relief(rect(0, 0, w, h), [(0, -0.002), (0.002, 0)]); panels = [relief(rect(x0, z0, x1, z1), PANEL) for x0, x1 in xs for z0, z1 in zs]
        for _, middle in panels: fill(middle)
        fill(edge, *[p[0] for p in panels]); me = bpy.data.meshes.new(part); bm.to_mesh(me); bm.free(); o = add(part, me, mat, role="dynamic", parent=leaf); harden(o, 40); leaf = leaf or o
    bm = bmesh.new(); a, b = ([bm.verts.new((x, y, z)) for x, z in rect(0, 0, w, h)(0)] for y in (0.002, t - 0.002))
    for k in range(4): bm.faces.new((a[k], a[k - 1], b[k - 1], b[k]))
    me = bpy.data.meshes.new(f"{name}-edge"); bm.to_mesh(me); bm.free(); add(me.name, me, mat, role="dynamic", parent=leaf)
    x, s = (w - 0.06, -1) if latch == "right" else (0.06, 1)
    for y, out in ((0, -1), (t, 1)):
        parts = [turned([(0, 0.010), (0.024, 0.010), (0.031, 0.006), (0.032, 0)], x, y, 0.93, out), turned([(0, 0.050), (0.008, 0.050), (0.010, 0.046), (0.010, 0.008)], x, y, 0.93, out),
                 tube("lever", [Vector((x + s * u, y + out * (0.045 + b), 0.93 + v)) for u, v, b in ((-0.006, 0, 0), (0.02, 0, 0.001), (0.05, 0.001, 0.002), (0.085, 0, 0), (0.108, -0.002, -0.004))], [0.009, 0.009, 0.0078, 0.007, 0.006], handle, role="dynamic")]
        join(f"handle-{'in' if out > 0 else 'out'}-{name}", parts).parent = leaf
    return leaf


def turned(profile, x, y, z, out):
    o = lathe("turned", profile, "metal-black", segments=40, role="dynamic")
    o.rotation_euler = (math.radians(-90 * out), 0, 0); o.location = (x, y, z); return o


def came(bm, pts, closed, y, half=0.0024, rise=0.0032):
    """A thin metal strip along a line, showing on both sides of the pane."""
    n, rings = len(pts), []
    for k, (x, z) in enumerate(pts):
        a = pts[k - 1] if closed or k else pts[k]; b = pts[(k + 1) % n] if closed or k < n - 1 else pts[k]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized(); nx, nz = -d.y * half, d.x * half
        rings.append([bm.verts.new((x + nx * p, y + rise * q, z + nz * p)) for p, q in ((-1, -0.4), (-0.4, -1), (0.4, -1), (1, -0.4), (1, 0.4), (0.4, 1), (-0.4, 1), (-1, 0.4))])
    fs = []
    for a, b in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
        fs += [bm.faces.new((a[i], a[i - 1], b[i - 1], b[i])) for i in range(8)]
    bmesh.ops.recalc_face_normals(bm, faces=fs)
