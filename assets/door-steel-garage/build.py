"""The door between the foyer and the garage. It opens into the foyer, hinges on the left, and has weatherstripping and a threshold."""
from openkit import *

W, TOP, T, X, KNOB = 0.81, 2.03, 0.044, 0.3905, "metal-bronze-dark"


def build():
    door_frame(-W / 2, W / 2, TOP, THIN, T, strip="rubber-black"); w = 0.781; v = 0.240; m = 0.112
    d = leaf("door", 0.0015, w, 0.014, TOP - 0.0155, T, panels=[(x, a, x + v, b) for x in (m, w - m - v) for a, b in ((0.185, 0.720), (0.915, 1.480), (1.585, TOP - 0.150))])
    for side, y, out in (("in", 0.0, -1), ("out", T, 1)): parts = []; knob(w - 0.064, y, 0.93, out, KNOB, parts); join(f"knob-{side}", parts).parent = d
    box("latch", (w - 0.0012, T * 0.24, 0.90), (w + 0.0002, T * 0.76, 0.96), KNOB, bevel=0.0005, role="dynamic").parent = d
    box("sweep", (0.004, 0.006, 0.0050), (w - 0.002, T - 0.006, 0.016), "rubber-black", bevel=0.002, role="dynamic").parent = d
    hinges("hinge", d, 0.0, 1, (0.25, 1.03, 1.82), "metal-nickel-brushed", T, at=(-X, -THIN, 0)); hang(d, -X, -THIN)
    bm = bmesh.new(); q = [(-THIN - 0.004, 0), (-THIN + 0.008, 0.0040), (-0.012, 0.0060), (0.035, 0.0060), (THIN + 0.010, 0.0040), (THIN + 0.022, 0)]; r = [[bm.verts.new((x, y, z)) for y, z in q] for x in (-W / 2 + 0.0005, W / 2 - 0.0005)]
    for k in range(5): bm.faces.new((r[0][k], r[1][k], r[1][k + 1], r[0][k + 1]))
    me = bpy.data.meshes.new("threshold"); bm.to_mesh(me); bm.free(); smooth(add("threshold", me, "metal-aluminum-satin"), 30); finish()
