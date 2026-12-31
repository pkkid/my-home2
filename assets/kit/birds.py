"""Birds cut from flat sheet metal: an outline with openings, traced from the video. Points are in pixels of the tracing, y down."""
import sys
from bl.common import *
from famkit import *

DOWN = [[(80, 385), (130, 203), (500, 285), (612, 57), (665, 180), (603, 440), (480, 492), (355, 862), (305, 500), (200, 335)], [(155, 250), (186, 300), (135, 322)], [(612, 148), (627, 180), (575, 395), (528, 300)], [(203, 258), (497, 322), (545, 425), (503, 442), (515, 392), (287, 352), (290, 410)], [(322, 393), (467, 418), (367, 715)]]
UP = [[(75, 617), (205, 470), (335, 450), (383, 487), (543, 45), (687, 425), (885, 150), (937, 365), (790, 570), (922, 748), (750, 710), (343, 780), (265, 605)], [(228, 515), (245, 565), (175, 570)], [(273, 505), (335, 493), (410, 553), (355, 610), (632, 685), (363, 735)], [(543, 180), (625, 380), (450, 530), (415, 510)], [(640, 428), (672, 515), (690, 515), (812, 670), (443, 590)], [(865, 258), (890, 350), (760, 535), (712, 470)]]


def bird(shapes, W, H, t=0.0030, gap=0.0025):
    P = shapes[0]; x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P); put = lambda p: ((p[0] - (x0 + x1) / 2) / (x1 - x0) * W, ((y0 + y1) / 2 - p[1]) / (y1 - y0) * H)
    c = bpy.data.curves.new("bird", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = t / 2 - 0.0004; c.bevel_depth = 0.0004; c.bevel_resolution = 1; c.offset = -0.0004
    for s in shapes: q = c.splines.new("POLY"); q.points.add(len(s) - 1); q.use_cyclic_u = True; [setattr(a, "co", (*put(p), 0, 1)) for a, p in zip(q.points, s)]
    o = bpy.data.objects.new("bird", c); bpy.context.scene.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); me.materials.clear()
    m = Matrix.Translation((0, -gap - t / 2, 0)) @ Matrix.Rotation(math.radians(90), 4, "X"); me.transform(m); o = add("bird", me, "metal-black-powder"); harden(o, 30); world_uv(o); v = [Vector((p[0], p[1])) for p in map(put, P)]; return o, put
