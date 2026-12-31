"""The sliding glass door of the rec room, set far out in the thick wall, with pine boards around the niche. No grids. The left panel is on the room side and slides right."""
from winkit import *


def build():
    h = Hole("rec-slider"); H = h.half; F, T, Y, TOP = 0.034, 0.034, 0.052, h.z1; lap = 0.036; z0, z1 = 0.030, TOP - F; back = H + PROUD; P = Parts(Y); front, mid = Y - 0.014, Y + 0.052; x0, x1 = h.x0, h.x1
    s = legs(x0, 0, x1, TOP); P.put("frame-in", ring("f", s, soft([(0, front), (F + 0.010, front), (F + 0.010, Y - 0.003), (F, Y - 0.003), (F, mid)], 0.002), VINYL, closed=False)); P.put("frame-out", ring("f", s, soft([(F, mid), (F, Y + 0.078), (F + 0.008, Y + 0.078), (F + 0.008, back), (0, back)], 0.002), VINYL, closed=False))
    for where, prof in (("frame-in", [(front - 0.006, 0), (front - 0.002, 0.008), (front + 0.006, 0.019), (Y + 0.014, 0.019), (Y + 0.014, 0.027), (Y + 0.020, 0.027), (Y + 0.020, 0.019), (mid, 0.019)]), ("frame-out", [(mid, 0.019), (mid + 0.004, 0.019), (mid + 0.004, 0.028), (mid + 0.010, 0.028), (mid + 0.010, 0.019), (Y + 0.090, 0.017), (back + 0.014, 0.008), (back + 0.014, -0.012)])):
        prof = soft(prof, 0.0012); bm = bmesh.new(); r = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (x0 + 0.0005, x1 - 0.0005)]
        for k in range(len(prof) - 1): bm.faces.new((r[0][k], r[1][k], r[1][k + 1], r[0][k + 1]))
        me = bpy.data.meshes.new("sill"); bm.to_mesh(me); bm.free(); o = add("sill", me, VINYL); harden(o, 40); P.put(where, o)
    # the fixed panel on the right, outside
    r = 0.076; y = Y + 0.040; g = y + T / 2; shape = uneven(-lap, 0.020, x1 - F, z1, r, bottom=0.100); e = r - 0.012
    P.put("frame-in", ring("s", shape, soft([(0, g), (0, y), (e, y), (e + 0.003, y + 0.006), (r, y + 0.010), (r, g)], 0.002), VINYL)); P.put("frame-out", ring("s", shape, soft([(r, g), (r, y + T - 0.010), (e + 0.003, y + T - 0.006), (e, y + T), (0, y + T), (0, g)], 0.002), VINYL)); pane("pane-right", shape(r - 0.003), g)
    # the panel that slides, with a white pull at its left edge
    a, b = x0 + F + 0.002, lap; bead = [(-0.012, 0), (0, -0.0005), (0.003, -0.006), (0.012, -0.010)]; d = leaf("panel", a, b, 0.0275, z1 - 0.002, T, window=(a + 0.066, 0.0275 + 0.086, b - 0.066, z1 - 0.068), mat=VINYL, bead=bead)
    x = a + 0.036; zc = 1.02; parts = [box("h", (x - 0.021, -0.006, zc - 0.125), (x + 0.021, 0.001, zc + 0.125), VINYL, bevel=0.003, role="dynamic"), box("h", (x - 0.012, -0.014, zc - 0.022), (x - 0.002, -0.004, zc + 0.012), "metal-black", bevel=0.002, role="dynamic")]
    pts = [Vector((x + u, v, zc + w)) for u, v, w in ((0, -0.002, -0.098), (0.001, -0.022, -0.094), (0.004, -0.036, -0.075), (0.007, -0.041, -0.035), (0.008, -0.042, 0), (0.007, -0.041, 0.035), (0.004, -0.036, 0.075), (0.001, -0.022, 0.094), (0, -0.002, 0.098))]; parts.append(tube("h", pts, [0.0085, 0.0085, 0.0088, 0.0098, 0.0102, 0.0098, 0.0088, 0.0085, 0.0085], VINYL, segments=14, role="dynamic"))
    parts.append(tube("h", [Vector((x, T + v, zc + w)) for v, w in ((0.0, -0.07), (0.003, -0.066), (0.005, -0.04), (0.005, 0.04), (0.003, 0.066), (0.0, 0.07))], [0.004] * 6, VINYL, segments=10, role="dynamic")); join("handle", parts).parent = d
    seal = [box("w", (b - 0.004, T, 0.05), (b - 0.001, T + 0.0055, z1 - 0.03), "rubber-black", bevel=0, role="dynamic"), box("w", (a - 0.0018, 0.012, 0.04), (a + 0.0005, 0.022, z1 - 0.01), "rubber-black", bevel=0, role="dynamic")]; join("seal", seal).parent = d; d.location = (0, Y, 0); P.done()
    pine_lining(h, front + 0.001, seed=80, bottom=False, thick=0.014); pine_casing(h, 0.112, seed=90); finish()
