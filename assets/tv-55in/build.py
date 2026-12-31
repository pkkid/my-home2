"""Wall TV, 55 inch class: a sheet of black glass, a hair-thin black rim, a slim edge of brushed silver, and a flat back box against the wall.
The picture is its own object, "screen", with coordinates from 0 to 1 so the web app can draw on it."""
import bmesh, bpy
from bl.common import *
W, H, PW, PH, LOW = 1.230, 0.705, 1.2096, 0.6804, 0.0145        # outside, picture, and the strip under the picture
FRONT, GLASS = -.0500, -.0492


def flat(name, quads, mat):
    """Flat faces looking to the front: (x0, x1, z0, z1)."""
    bm = bmesh.new(); u = bm.loops.layers.uv.new("UVMap")
    for x0, x1, z0, z1 in quads:
        f = bm.faces.new([bm.verts.new((x, GLASS, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])
        for l in f.loops: l[u].uv = ((l.vert.co.x + PW / 2) / PW, (l.vert.co.z - LOW) / PH)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name, me, mat, role="dynamic")


def build():
    a, b, t = PW / 2, W / 2 - .0020, LOW + PH; q = .0032; top = H - q
    flat("screen", [(-a, a, LOW, t)], "screen-black-gloss")
    border = flat("glass-border", [(-b, -a, q, top), (a, b, q, top), (-a, a, q, LOW), (-a, a, t, top)], "screen-black-gloss"); border["role"] = "shell"
    rim = []; edge = []
    for lo, hi in (((-W / 2, 0, 0), (-b, 0, H)), ((b, 0, 0), (W / 2, 0, H)), ((-b, 0, 0), (b, 0, q)), ((-b, 0, H - .0020), (b, 0, H))):
        rim.append(box("rim", (lo[0], FRONT, lo[2]), (hi[0], -.0462, hi[2]), "metal-black", .0006))
    for lo, hi in (((-W / 2 + .0003, 0, .0003), (-b, 0, H - .0003)), ((b, 0, .0003), (W / 2 - .0003, 0, H - .0003)), ((-b, 0, .0003), (b, 0, q)), ((-b, 0, H - q), (b, 0, H - .0003))):
        edge.append(box("edge", (lo[0], -.0463, lo[2]), (hi[0], -.0315, hi[2]), "metal-aluminum-satin", .0012))
    join("tv-rim", rim); join("tv-edge", edge)
    back = [box("sensor", (-.030, FRONT + .0016, .0004), (.030, -.0400, .0030), "metal-black", .0006), box("panel", (-b, -.0335, .0022), (b, -.0300, H - .0022), "plastic-black-satin", .0008),
            box("back-box", (-.520, -.0302, .045), (.520, -.0070, .430), "plastic-black-satin", .010), box("rail", (-.21, -.0072, .235), (.21, 0, .375), "metal-black", .001)]
    for i in range(16): back.append(box("vent", (-.435 + i * .055, -.0302, .4295), (-.400 + i * .055, -.0140, .4304), "rubber-black", 0))
    join("tv-back", back)
