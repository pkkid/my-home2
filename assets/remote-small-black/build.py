"""The bed's own remote, lying on its back: a short rounded bar with two big rocker pairs, head and foot, each raise and lower, and a flat button.
A little drawing of the bed beside each pair says which part it moves. The top end points to +y."""
import math
import bmesh, bpy
from mathutils import Matrix
from bl.common import *
W, L, T = .045, .130, .0180


def loop(w, h, r, n=5):
    return [(sx * (w / 2 - r) + r * math.cos(math.radians(a0 + 90 * i / n)), sy * (h / 2 - r) + r * math.sin(math.radians(a0 + 90 * i / n))) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(n + 1)]


def solid(name, rings, mat, at=(0, 0), angle=45, bottom=False):
    """rings: (outline, height) from bottom to top, capped at the top."""
    bm = bmesh.new(); L_ = [[bm.verts.new((x + at[0], y + at[1], z)) for x, y in o] for o, z in rings]; n = len(L_[0])
    for a, b in zip(L_, L_[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if bottom: bm.faces.new(L_[0][::-1])
    bm.faces.new(L_[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); harden(o, angle); return o


def top(y): return T - .0016 * (abs(y) / (L / 2)) ** 2.2                   # the face falls a little toward both ends


def key(x, y, w, h, r, up=.0016, mat="rubber-black"):
    z = top(y); return solid("key", [(loop(w + .0010, h + .0010, r + .0005), z - .0006), (loop(w, h, r), z + .0002), (loop(w, h, r), z + up - .0006), (loop(w - .0004, h - .0004, r - .0002), z + up - .0002), (loop(w - .0014, h - .0014, r - .0007), z + up)], mat, (x, y), 60)


def mark(shapes, z):
    bm = bmesh.new()
    for s in shapes: bm.faces.new([bm.verts.new((x, y, z(y) if callable(z) else z)) for x, y in s])
    for f in bm.faces: f.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); me = bpy.data.meshes.new("mark"); bm.to_mesh(me); bm.free(); return add("mark", me, "plastic-silver-gray", role="dynamic")


def line(a, b, w=.0007):
    d = (b[0] - a[0], b[1] - a[1]); q = math.hypot(*d); n = (-d[1] / q * w / 2, d[0] / q * w / 2); return [(a[0] + n[0], a[1] + n[1]), (a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1]), (b[0] + n[0], b[1] + n[1])]


def build():
    P = []; bm = bmesh.new(); rings = []; R = .0180; N = 9
    for inset, z in ((.0075, 0), (.0040, .0010), (.0012, .0040), (0, .0085), (.0006, .0125), (.0022, .0155), (.0046, None), (.0100, None)):
        o = loop(W - 2 * inset, L - 2 * inset, R - inset, N); rings.append([bm.verts.new((x, y, (top(y) - (.0004 if inset < .005 else 0)) if z is None else z)) for x, y in o])
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1]); r = rings[-1]; m = n // 2                 # the face in strips across, so it can curve toward its ends
    q = N + 1; right = r[-q // 1:][::1] ; order_r = r[3 * q:] + r[:q]; order_l = (r[q:3 * q])[::-1]
    for i in range(len(order_r) - 1): bm.faces.new((order_r[i], order_r[i + 1], order_l[i + 1], order_l[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("body"); bm.to_mesh(me); bm.free(); body = add("body", me, "plastic-black-satin", role="dynamic"); smooth(body, 50); P.append(body)
    y1, y2 = .0290, -.0070; signs = []; tri = lambda x, y, up: [(x - .0036, y - .0020 * up), (x + .0036, y - .0020 * up), (x, y + .0024 * up)]
    for y in (y1, y2):                                                     # head, then feet: raise above, lower below
        for d in (-1, 1): P.append(key(.0060, y + d * .0079, .0220, .0142, .0050)); signs.append((tri(.0060, y + d * .0079, d), top(y + d * .0079) + .00166))
    P.append(key(.0060, -.0380, .0220, .0115, .0055)); signs.append((line((.0010, -.0380), (.0110, -.0380), .0009), top(-.0380) + .00166))
    bx = -.0128; art = []                                                  # the drawings: a bed from the side, its moving part tilted up
    for y, head in ((y1, True), (y2, False)):
        art += [line((bx - .0044, y - .0030), (bx + .0044, y - .0030)), line((bx - .0004, y - .0008), (bx + (.0044 if head else -.0044), y - .0008), .0011), line((bx - .0004, y - .0008), (bx + (-.0040 if head else .0040), y + .0030), .0011)]
    art += [line((bx - .0044, -.0395), (bx + .0044, -.0395)), line((bx - .0044, -.0373), (bx + .0044, -.0373), .0011)]
    P.append(mark(art, lambda y: top(y) + .00012))
    for s, z in signs: P.append(mark([s], z))
    led = lathe("led", [(.0011, -.0003), (.0011, .0002), (.0008, .0004), (0, .0005)], "plastic-smoke-dark", 10, role="dynamic"); led.data.transform(Matrix.Translation((.0060, .0520, top(.052)))); P.append(led)
    join("bed-remote", P)
