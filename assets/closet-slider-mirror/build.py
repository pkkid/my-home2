"""The closet of the back left bedroom: two mirrors in thin metal frames that pass each other on a floor track, under a white header board."""
from openkit import *

W, TOP, PW, METAL, RIM = 1.1, 2.05, 0.572, "metal-aluminum-satin", 0.0045


def panel(name, x0, x1, y, z0, z1, pull):
    s = rect(x0, z0, x1, z1); t = 0.022
    o = ring(name, s, soft([(0, t), (0, 0), (RIM, 0), (RIM, 0.0045)], 0.0012), METAL, role="dynamic")
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, 0.0032, z)) for x, z in s(RIM - 0.0005)]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); add(f"{name}-mirror", me, "mirror-silver", role="mirror", parent=o)
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, t, z)) for x, z in s(0)][::-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); add(f"{name}-back", me, "paint-brown-black", role="dynamic", parent=o)
    if RIM > 0.01:                                      # a finger grip along the frame
        s = 1 if pull == x0 else -1; g = tube("grip", [Vector((pull + s * 0.008, -0.004, 0.80)), Vector((pull + s * 0.008, -0.0045, 1.0)), Vector((pull + s * 0.008, -0.004, 1.20))], [0.0045, 0.0045, 0.0045], METAL, segments=10, role="dynamic"); g.name = f"{name}-grip"; g.parent = o
    o.location = (0, y, 0); return o


def build():
    a = W / 2 - 0.004; z1 = TOP - 0.030; panel("panel-left", -a, -a + PW, -0.012, 0.016, z1, -a); panel("panel-right", a - PW, a, -0.044, 0.016, z1, a)
    box("header", (-W / 2 - 0.020, -THIN - 0.018, TOP - 0.040), (W / 2 + 0.020, -THIN, TOP + 0.032), TRIM, bevel=0.003)
    q = soft([(-0.050, TOP - 0.0005), (-0.050, TOP - 0.052), (-0.047, TOP - 0.052), (-0.047, TOP - 0.004), (0.012, TOP - 0.004), (0.012, TOP - 0.045), (0.015, TOP - 0.045), (0.015, TOP - 0.0005)], 0.0006)
    low = soft([(-0.054, 0), (-0.051, 0.0055), (-0.0345, 0.0055), (-0.0345, 0.0115), (-0.0315, 0.0115), (-0.0315, 0.0055), (-0.0025, 0.0055), (-0.0025, 0.0115), (0.0005, 0.0115), (0.0005, 0.0055), (0.017, 0.0055), (0.020, 0)], 0.0006)
    for name, prof in (("track-top", q[::-1]), ("track-floor", low)):
        bm = bmesh.new(); r = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-W / 2 + 0.001, W / 2 - 0.001)]
        for k in range(len(prof) - 1): bm.faces.new((r[0][k], r[1][k], r[1][k + 1], r[0][k + 1]) )
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); harden(add(name, me, METAL), 40)
    finish()
