"""Small square floodlight on a knuckle above its wall plate: a black cast box, a hinged front frame, clear glass, a folded reflector, and a glowing tube. The back of the plate is at y=0, the origin in its middle."""
from bl.common import *
from porchkit import *

BLACK = "metal-black-powder"


def build():
    p = [prism("plate", [(0, 0.036, 0.057, 0.006), (0.0100, 0.036, 0.057, 0.006), (0.0130, 0.033, 0.054, 0.006)], BLACK, wall=True, corner=5)]
    for z in (-0.041, 0.041): p += screw((0, -0.0130, z), (0, -1, 0), 0.0042, BLACK, role="shell")
    p.append(tube_("arm", [(0, -0.012, 0.010), (0, -0.034, 0.012), (0, -0.046, 0.022), (0, -0.048, 0.040)], 0.0085)); k = Vector((0, -0.048, 0.050)); p.append(place(turned("knuckle", [(0, -0.013), (0.0115, -0.013), (0.0125, -0.0118), (0.0125, 0.0118), (0.0115, 0.013), (0, 0.013)], BLACK, 24), k, (1, 0, 0))); p += screw(k + Vector((0.0130, 0, 0)), (1, 0, 0), 0.0050, BLACK, role="shell")
    # head, drawn looking along +Z with its top toward +Y
    hw, hh = 0.078, 0.058; h = [loft_("case", [outline3(hw * 0.62, hh * 0.55, 0.008, -0.050), outline3(hw * 0.66, hh * 0.60, 0.009, -0.048), outline3(hw - 0.006, hh - 0.006, 0.010, -0.016), outline3(hw - 0.003, hh - 0.003, 0.010, -0.009)], BLACK, angle=25)]
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(q) for q in outline3(hw * 0.62, hh * 0.55, 0.008, -0.050)][::-1]); h.append(finish("case back", bm, BLACK, "shell", fix=False)); world_uv(h[-1])
    h.append(hoop("frame", [(0.0, -0.0090), (0.0, -0.0010), (0.0012, 0.0008), (0.0110, 0.0016), (0.0130, 0.0004), (0.0135, -0.0030), (0.0135, -0.0090)], hw, hh, 0.011, BLACK, corner=5))
    for i in range(5): x = (i - 2) * 0.017; h.append(box("fin", (x - 0.0012, -0.030, -0.0580), (x + 0.0012, 0.030, -0.0470), BLACK, 0.0005))
    for s in (-1, 1): h.append(box("latch", (s * 0.046 - 0.007, -hh - 0.0030, -0.014), (s * 0.046 + 0.007, -hh + 0.004, 0.0004), BLACK, 0.0012))
    pan, glass, glow, ends = halogen(hw - 0.0130, hh - 0.0130, 0.034, BLACK, 0.004, 0.078); look = Vector((0, -0.88, -0.47)).normalized(); up = Vector((0, 0, 1)); up = (up - look * up.dot(look)).normalized(); side = up.cross(look); M = Matrix.Translation(k + Vector((0, 0, 0.006)) + look * 0.030 + up * 0.050) @ Matrix((side, up, look)).transposed().to_4x4()
    h.append(slab("foot", [(-0.062, -0.052), (-0.046, -0.052), (-0.030, -0.026), (-0.036, -0.014), (-0.046, -0.014)], -0.0100, 0.0100, BLACK, (1, 0, 0), 1, bevel=0.001)); turn_all(h[-1:], Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    recalc(h[-1]); turn_all(h + [pan, glass, glow] + ends, M); fuse("fixture", p + h + [pan] + ends); glass.name = "front-glass"; glow.name = "bulbs"


def recalc(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()


def tube_(name, pts, r): return rod(name, bend(pts, 4), r, BLACK, 16, role="shell")
