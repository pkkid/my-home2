"""White wall plates with real US sizes, wall at y=0: rocker switch, rocker beside a fan control, and the parts they share with the outlet."""
from bl.common import *
from lampkit import *

WHITE, DARK = "plastic-white", "plastic-black-matte"
SINGLE, DOUBLE, TALL = 0.0350, 0.0580, 0.0570              # half sizes
OPEN = (0.01680, 0.03360)                                   # half of the opening for a rocker or an insert


def plate(half, openings=()):
    """A plate with a soft edge and rectangular openings at the given x positions."""
    o = prism("plate", [(0, half - 0.0003, TALL - 0.0003, 0.0030), (0.0018, half, TALL, 0.0032), (0.0036, half - 0.0010, TALL - 0.0010, 0.0030), (0.0048, half - 0.0030, TALL - 0.0030, 0.0026), (0.0053, half - 0.0055, TALL - 0.0055, 0.0020)], WHITE, corner=3)
    for v in o.data.vertices: x, y, z = v.co; v.co = (x, -z, y)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    for m in list(o.modifiers): o.modifiers.remove(m)
    for x in openings: cut(o, (x - OPEN[0], -0.02, -OPEN[1]), (x + OPEN[0], -0.0006, OPEN[1]))
    apply(o)
    if o.data.has_custom_normals:
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.mesh.customdata_custom_splitnormals_clear()
    harden(o, 20); world_uv(o); return o


def screw(x, z, turn=80):
    """A small oval-head screw with a slot."""
    h = lathe("screw", [(0.0031, 0.0048), (0.0031, 0.0056), (0.0024, 0.0062), (0, 0.0064)], WHITE, segments=12); smooth(h, 50); place(h, (x, 0, z), (0, -1, 0)); s = box("slot", (-0.0026, -0.00655, -0.00045), (0.0026, -0.0058, 0.00045), DARK, 0); s.data.transform(Matrix.Rotation(math.radians(turn), 4, "Y")); s.location = (x, 0, z); return [h, apply_transform(s)]


def rocker(x):
    """The paddle, at rest in the off position: its top stands out. It turns 6 degrees about x to switch on."""
    w, h = 0.0159, 0.0327; side = [(h, -0.0066), (h - 0.0012, -0.0078), (h * 0.5, -0.0067), (0.0, -0.0060), (-h * 0.5, -0.0067), (-h + 0.0012, -0.0078), (-h, -0.0066)]
    bm = bmesh.new(); L = []
    for sx, inn, back in ((-w, 0, 0.0035), (-w, 0, 0), (-w + 0.0007, 0.0007, 0), (w - 0.0007, 0.0007, 0), (w, 0, 0), (w, 0, 0.0035)):
        L.append([bm.verts.new((sx, (y - (inn if back == 0 else -back)) if True else y, z)) for z, y in side])
    for a, b in zip(L, L[1:]):
        for k in range(len(side) - 1): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    for k in (0, len(side) - 1): bm.faces.new([r[k] for r in L])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); f = max(bm.faces, key=lambda f: f.calc_area())
    if f.normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("rocker"); me.transform(Matrix.Identity(4)); bm.to_mesh(me); bm.free(); me.transform(Matrix.Translation((0, 0.0022, 0)) @ Matrix.Rotation(math.radians(3), 4, "X")); o = add("rocker", me, WHITE, role="dynamic"); smooth(o, 25); world_uv(o); o.location = (x, -0.0022, 0); return o


def frame(x):
    """The still part around a rocker: a thin collar, and the dark bottom of the opening."""
    out = [box("well", (x - OPEN[0], -0.0012, -OPEN[1]), (x + OPEN[0], -0.0005, OPEN[1]), DARK, 0)]; return out


def build():
    plates = [plate(SINGLE, (0,)), *frame(0), *screw(0, 0.0484, 75), *screw(0, -0.0484, 100)]; fuse("plate", plates); rocker(0)
