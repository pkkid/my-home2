"""Older floodlight with a rounded face and a finned back. It hangs from an arm under the eave and looks down and forward (-Y). The mounting plate is at height 0."""
from bl.common import *
from porchkit import *

BRONZE = "metal-bronze-dark"


def build():
    p = [turned("plate", [(0.0470, 0.0), (0.0490, -0.0015), (0.0490, -0.0090), (0.0465, -0.0130), (0.0400, -0.0150), (0.0140, -0.0170), (0.0120, -0.0200), (0, -0.0205)], BRONZE, 40)]
    for x in (-0.028, 0.028): p += screw((x, 0, -0.0156), (0, 0, -1), 0.0042, BRONZE, role="shell")
    k = Vector((0, 0.012, -0.066)); p.append(rod("arm", bend([(0, 0, -0.017), (0, 0.001, -0.032), (0, 0.007, -0.048), k], 4), 0.0095, BRONZE, 16, role="shell")); p.append(turned("nut", [(0.0100, -0.0200), (0.0145, -0.0205), (0.0155, -0.0220), (0.0155, -0.0290), (0.0145, -0.0305), (0.0095, -0.0310)], BRONZE, 6))
    p.append(place(turned("knuckle", [(0, -0.0150), (0.0140, -0.0150), (0.0155, -0.0135), (0.0155, -0.0010), (0.0145, 0.0), (0.0155, 0.0010), (0.0155, 0.0135), (0.0140, 0.0150), (0, 0.0150)], BRONZE, 28), k, (1, 0, 0))); p += screw(k + Vector((0.0149, 0, 0)), (1, 0, 0), 0.0060, BRONZE, role="shell")
    hw, hh, r = 0.099, 0.074, 0.024; h = [loft_("case", [outline3(hw * 0.52, hh * 0.46, 0.014, -0.078, 7), outline3(hw * 0.60, hh * 0.54, 0.018, -0.075, 7), outline3(hw * 0.80, hh * 0.76, 0.021, -0.052, 7), outline3(hw * 0.93, hh * 0.91, 0.023, -0.026, 7), outline3(hw - 0.004, hh - 0.004, r - 0.002, -0.0120, 7)], BRONZE, angle=40)]
    bm = bmesh.new(); bm.faces.new([bm.verts.new(q) for q in outline3(hw * 0.52, hh * 0.46, 0.014, -0.078, 7)][::-1]); h.append(finish("case back", bm, BRONZE, "shell", fix=False)); world_uv(h[-1])
    h.append(hoop("frame", [(0.0014, -0.0125), (0.0, -0.0110), (0.0, -0.0020), (0.0020, 0.0010), (0.0060, 0.0022), (0.0100, 0.0018), (0.0125, 0.0), (0.0130, -0.0030), (0.0130, -0.0125)], hw, hh, r, BRONZE, corner=8))
    for i in range(9):                                                    # cooling fins follow the round back
        x = (i - 4) * 0.0165; q = 1 - (x / hw) ** 2 * 0.55; f = extrude("fin", [(-hh * 0.80 * q, -0.034), (-hh * 0.56 * q, -0.078), (-hh * 0.40 * q, -0.0880 * (0.90 + 0.1 * q)), (hh * 0.40 * q, -0.0880 * (0.90 + 0.1 * q)), (hh * 0.56 * q, -0.078), (hh * 0.80 * q, -0.034), (hh * 0.70 * q, -0.050), (hh * 0.46 * q, -0.0720), (-hh * 0.46 * q, -0.0720), (-hh * 0.70 * q, -0.050)], 0.0026, BRONZE, axis="x", at=x - 0.0013, bevel=0.0008); h.append(f)
    for s in (-1, 1): h += screw((s * (hw - 0.0065), 0, 0.0018), (0, 0, 1), 0.0032, BRONZE, role="shell")
    pan, glass, glow, ends = halogen(hw - 0.0125, hh - 0.0125, 0.052, BRONZE, r - 0.0125, 0.085); look = Vector((0, -0.74, -0.67)).normalized(); up = Vector((0, 0, 1)); up = (up - look * up.dot(look)).normalized(); side = up.cross(look); M = Matrix.Translation(k + look * 0.060 - up * 0.080) @ Matrix((side, up, look)).transposed().to_4x4()
    ear = extrude("ear", [(-0.052, 0.050), (-0.030, 0.050), (-0.044, 0.084), (-0.052, 0.094), (-0.064, 0.092), (-0.072, 0.080), (-0.068, 0.066)], 0.0090, BRONZE, axis="x", at=-0.0045, bevel=0.0015); turn_all([ear], Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); bm = bmesh.new(); bm.from_mesh(ear.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(ear.data); bm.free(); h.append(ear)
    turn_all(h + [pan, glass, glow] + ends, M); fuse("fixture", p + h + [pan] + ends); glass.name = "front-glass"; glow.name = "bulbs"
