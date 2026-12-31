"""The glass door between the breakfast nook and the deck. It opens into the room, hinges on the right."""
from openkit import *

W, TOP, T = 0.81, 2.044, 0.044
BRASS, X = "metal-brass-polished", 0.3905                # X: hinge line


def build():
    x0, x1 = -W / 2, W / 2; door_frame(x0, x1, TOP, WALL, T, out=WALL + 0.012, strip="rubber-black"); w = 0.781; c = -w / 2
    d = leaf("door", -w, -0.0015, 0.014, TOP - 0.0155, T, panels=[(c - 0.285, 0.185, c - 0.030, 0.590), (c + 0.030, 0.185, c + 0.285, 0.590)], window=(c - 0.290, 0.735, c + 0.290, 1.895), bars=(3, 4))
    for side, y, out in (("in", 0.0, -1), ("out", T, 1)):
        parts = []; knob(-w + 0.066, y, 0.93, out, BRASS, parts); bolt(-w + 0.066, y, 1.075, out, BRASS, parts, turn=out < 0); join(f"knob-{side}", parts).parent = d
    plates = [box("p", (-w - 0.0002, T * 0.24, z - h), (-w + 0.0012, T * 0.76, z + h), BRASS, bevel=0.0005, role="dynamic") for z, h in ((0.93, 0.029), (1.075, 0.027))]; join("latch", plates).parent = d
    sweep_ = box("sweep", (-w + 0.002, 0.006, 0.0045), (-0.004, T - 0.006, 0.016), "rubber-black", bevel=0.002, role="dynamic"); sweep_.parent = d
    hinges("hinge", d, 0.0, -1, (0.25, 1.05, 1.83), "metal-nickel-brushed", T, at=(X, -WALL, 0)); hang(d, X, -WALL)
    for name, a, b in (("threshold-in", -WALL - 0.004, -0.036), ("threshold-out", -0.036, WALL + 0.030)):
        front = name.endswith("in"); q = [(a, 0), (a + 0.010, 0.0035), (b, 0.0055)] if front else [(a, 0.0055), (b - 0.012, 0.0045), (b, -0.012)]
        bm = bmesh.new(); r = [[bm.verts.new((x, y, z)) for y, z in q] for x in (x0 + 0.0005, x1 - 0.0005)]
        for k in range(2): bm.faces.new((r[0][k], r[1][k], r[1][k + 1], r[0][k + 1]))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); smooth(add(name, me, "metal-aluminum-satin"), 30)
    casing("casing-frame", legs(x0, 0, x1, TOP), profile=FLAT, width=0.092); finish()
