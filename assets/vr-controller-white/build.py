"""A VR controller lying on its back: a short grip, a round face with a stick and buttons, and a trigger. No ring, as on newer ones. The head points
to +Y, the grip to -Y, the face up. Millimeters in the numbers. side: -1 makes the one for the left hand."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from bl.common import *
MM = .001


def shell(name, rows, mat, n=28, angle=50):
    """rows: middle, half width, half height, and the direction it runs in at that point, from one end to the other."""
    bm = bmesh.new(); R = []
    for at, w, h, way in rows:
        d = Vector(way).normalized(); x = Vector((1, 0, 0)); z = x.cross(d).normalized(); R.append([bm.verts.new((Vector(at) + x * (w * math.copysign(abs(math.cos(a)) ** .86, math.cos(a))) + z * (h * math.copysign(abs(math.sin(a)) ** .86, math.sin(a)))) * MM) for a in (2 * math.pi * k / n for k in range(n))])
    for a, b in zip(R, R[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, angle); return o


def disc(name, at, way, profile, mat, segments=24):
    o = lathe(name, [(r * MM, z * MM) for r, z in profile], mat, segments, role="dynamic"); o.data.transform(Matrix.Translation(Vector(at) * MM) @ Vector((0, 0, 1)).rotation_difference(Vector(way)).to_matrix().to_4x4()); return o


def build(side=1):
    up = Vector((0, .16, 1)).normalized(); face = Vector((0, 4, 40)); P = []
    # The grip, which ends in a round foot, and the head it grows into
    P.append(shell("grip", [((0, -79.6, 14.4), 5, 5, (0, 1, .10)), ((0, -79, 14.5), 9.5, 9, (0, 1, .10)), ((0, -76.5, 14.7), 12.6, 11.8, (0, 1, .1)), ((0, -71, 15.2), 14.2, 13.4, (0, 1, .10)), ((0, -56, 17), 14.6, 14, (0, 1, .13)), ((0, -38, 19.6), 14.8, 14.4, (0, 1, .15)), ((0, -20, 22.6), 16.4, 14.8, (0, 1, .17)), ((0, -6, 25), 19.5, 14.2, (0, 1, .18)), ((0, 8, 27), 20.8, 12.6, (0, 1, .14)), ((0, 19, 28), 18, 10.6, (0, 1, .08)), ((0, 26, 28), 12.5, 7.5, (0, 1, 0)), ((0, 28.6, 28), 6, 3.8, (0, 1, 0))], "plastic-headset-white"))
    P.append(disc("face", face - up * 5, up, [(22.4, -9), (22.9, 1.6), (22.4, 3.6), (21.2, 4.7), (19, 5.1), (0, 5.3)], "plastic-headset-white", 48))
    # The stick, two buttons, and a small flat one
    s = side; stick = face + Vector((-8.2 * s, 3.5, 0)); P.append(disc("socket", stick + up * .2, up, [(8.6, 0), (8.6, .55), (8.0, .75), (7.6, .2), (0, .15)], "plastic-black-satin", 32)); P.append(disc("stick", stick, up, [(3.4, .3), (3.2, 4.2), (6.6, 5.2), (7.2, 6.0), (7.1, 6.7), (6.2, 7.1), (4.6, 6.5), (0, 6.2)], "rubber-black", 28))
    for x, y in ((6.6, -4.6), (11.2, 5.6)): P.append(disc("button", face + Vector((x * s, y, -y * .16)), up, [(4.4, -.2), (4.4, 1.3), (3.9, 1.8), (0, 2.0)], "plastic-headset-white", 24)); P.append(disc("gap", face + Vector((x * s, y, -y * .16)), up, [(4.9, 0), (4.9, .42), (0, .42)], "plastic-black-satin", 24))
    P.append(disc("menu", face + Vector((-4.5 * s, -11.5, 1.8)), up, [(2.4, -.2), (2.4, .7), (2, .9), (0, .9)], "plastic-headset-gray", 18))
    # The trigger below the head, and the key under the middle finger
    P.append(shell("trigger", [((0, 10, 18.1), 5, 3, (0, 1, -.2)), ((0, 14, 17.1), 8.2, 5.4, (0, 1, -.2)), ((0, 22, 16.1), 8.6, 5.6, (0, 1, .1)), ((0, 29, 17.5), 7.8, 4.4, (0, 1, .5)), ((0, 32.5, 19.9), 5, 2.4, (0, 1, .8))], "plastic-black-satin", 20))
    P.append(shell("grip-key", [((-13.4 * s, -36, 18), 1.6, 3, (0, 1, .1)), ((-13.6 * s, -33, 18.4), 3, 5.4, (0, 1, .1)), ((-14.2 * s, -21, 20.4), 3.6, 5.8, (0, 1, .1)), ((-14.6 * s, -9, 22.4), 3, 5, (0, 1, .1)), ((-14.4 * s, -6, 22.8), 1.4, 2.6, (0, 1, .1))], "plastic-headset-gray", 16))
    for o in P:
        if "uv0" not in o.data.uv_layers: world_uv(o)
    o = join("vr-controller", P); V = o.data.vertices
    # It lies on the end of the grip and on the trigger: the line under both becomes the floor
    low = lambda part: min((v.co for v in V if part(v.co.y / MM)), key=lambda c: c.z)
    for _ in range(4): foot, front = low(lambda y: y < -40).copy(), low(lambda y: y > 5).copy(); o.data.transform(Matrix.Rotation(-math.atan2(front.z - foot.z, front.y - foot.y), 4, "X"))
    lo = [min(v.co[i] for v in V) for i in range(3)]; hi = [max(v.co[i] for v in V) for i in range(3)]; o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); o.data.update()
