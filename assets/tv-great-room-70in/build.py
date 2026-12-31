"""Wall TV: a sheet of black glass in a hair-thin metal rim, a slim edge, a thicker back box, and a wall bracket.
The picture is its own object, "screen", with coordinates from 0 to 1 so the web app can draw on it."""
import bmesh, bpy
from bl.common import *
W, H, PW, PH, LOW = 1.560, 0.875, 1.5300, 0.8606, 0.0118          # outside, picture, and the strip under the picture
FRONT, GLASS = -.0350, -.0343


def flat(name, quads, mat, uv=None):
    """Flat faces looking to the front: (x0, x1, z0, z1)."""
    bm = bmesh.new(); u = bm.loops.layers.uv.new("UVMap")
    for x0, x1, z0, z1 in quads:
        f = bm.faces.new([bm.verts.new((x, GLASS, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))])
        for l in f.loops: l[u].uv = ((l.vert.co.x + PW / 2) / PW, (l.vert.co.z - LOW) / PH)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name, me, mat, role="dynamic")


def build():
    a, b, t = PW / 2, W / 2 - .0022, LOW + PH
    flat("screen", [(-a, a, LOW, t)], "screen-black-gloss")
    border = flat("glass-border", [(-b, -a, .0022, H - .0022), (a, b, .0022, H - .0022), (-a, a, .0022, LOW), (-a, a, t, H - .0022)], "screen-black-gloss"); border["role"] = "shell"
    rim = [box("rim", lo, hi, "metal-black", .0007) for lo, hi in (((-W / 2, FRONT, 0), (-b, -.0215, H)), ((b, FRONT, 0), (W / 2, -.0215, H)), ((-b - .0003, FRONT, 0), (b + .0003, -.0215, .0022)), ((-b - .0003, FRONT, H - .0022), (b + .0003, -.0215, H)))]
    rim.append(box("sensor", (-.024, FRONT + .0012, -.0035), (.024, -.0260, .0010), "metal-black", .0010))
    rim.append(box("back-plate", (-b - .0004, -.0225, .0018), (b + .0004, -.0205, H - .0018), "metal-black", 0))
    shell = join("tv-rim", rim)
    back = [box("back-box", (-.55, -.0207, .055), (.55, .0110, .570), "plastic-black-satin", .012), box("bracket-rail", (-.30, .0290, .360), (.30, .0350, .500), "metal-black", .001)]
    for s in (-1, 1): back.append(box("bracket-arm", (s * .20 - .016, .0108, .200), (s * .20 + .016, .0300, .540), "metal-black", .002))
    for i in range(14): back.append(box("vent", (-.42 + i * .06, .0108, .530), (-.385 + i * .06, .0114, .534), "rubber-black", 0))
    join("tv-back", back)
    for o in bpy.data.objects:                                        # the sensor hangs 3.5 mm below the rim: put the lowest point at 0
        for v in o.data.vertices: v.co.z += .0035
