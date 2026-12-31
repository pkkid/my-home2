"""TV remote lying on its back: a slim satin body with rows of soft rubber buttons. The top end points to +y. Only plain symbols."""
import math
import bmesh, bpy
from mathutils import Matrix
from bl.common import *
W, L, T = .045, .170, .0186


def key(x, y, w, h, mat="rubber-black", up=.0014, r=.0011):
    """A small raised button with a rounded outline and an eased top."""
    bm = bmesh.new(); r = min(w, h) * .32; ring = lambda i, z: [bm.verts.new((x + sx * (w / 2 - r) + (r - i) * math.cos(math.radians(a)), y + sy * (h / 2 - r) + (r - i) * math.sin(math.radians(a)), z)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in (a0 + 15, a0 + 75)]
    rings = [ring(0, T - .001), ring(0, T + up - .0004), ring(.0005, T + up)]
    for a, b in zip(rings, rings[1:]):
        for k in range(8): bm.faces.new((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]))
    bm.faces.new(rings[-1]); me = bpy.data.meshes.new("key"); bm.to_mesh(me); bm.free(); o = add("key", me, mat, role="dynamic"); smooth(o, 50); return o


def mark(shapes, z):
    """Printed symbols: thin flat shapes lying on a button."""
    bm = bmesh.new()
    for s in shapes: bm.faces.new([bm.verts.new((x, y, z)) for x, y in s])
    for f in bm.faces: f.normal_update()
    bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); me = bpy.data.meshes.new("mark"); bm.to_mesh(me); bm.free(); return add("mark", me, "plastic-silver-gray", role="dynamic")


def build():
    outline = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for a in range(0, 91, 18): outline.append((sx, sy, math.radians(a0 + a)))
    bm = bmesh.new(); R = .0085; rings = []
    for inset, z in ((.0060, 0), (.0022, .0014), (.0004, .0060), (.0010, .0176), (.0024, T)):
        rings.append([bm.verts.new((sx * (W / 2 - R) + (R - inset) * math.cos(a), sy * (L / 2 - R) + (R - inset) * math.sin(a), z)) for sx, sy, a in outline])
    n = len(outline)
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); me = bpy.data.meshes.new("body"); bm.to_mesh(me); bm.free(); body = add("body", me, "plastic-black-satin", role="dynamic"); harden(body, 50)
    P = [body, key(-.0125, .0735, .0080, .0080)]
    P += [key(x, y, .0088, .0056) for y in (.0600, .0510, .0420, .0330) for x in (-.0130, 0, .0130)]
    P += [key(s * .0148, y, .0068, .0056) for y in (.0205, -.0235) for s in (-1, 1)]
    P += [key(s * .0130, -.0385, .0088, .0165) for s in (-1, 1)] + [key(0, -.0385, .0088, .0070)]
    P += [key(x, y, .0088, .0050) for y in (-.0580, -.0680) for x in (-.0130, 0, .0130)]
    ring = lathe("ring", [(.0060, T - .001), (.0060, T + .0008), (.0068, T + .0013), (.0105, T + .0013), (.0116, T + .0007), (.0118, T - .001)], "rubber-black", 16, role="dynamic"); ok = lathe("ok", [(.0053, T - .001), (.0053, T + .0010), (.0046, T + .0015), (0, T + .0016)], "rubber-black", 12, role="dynamic")
    for o in (ring, ok): o.data.transform(Matrix.Translation((0, -.0015, 0))); P.append(o)
    rect = lambda x, y, w, h: [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    arc = [[(-.0125 + r * math.sin(a), .0733 + r * math.cos(a)) for r, a in ((.0020, a0), (.0025, a0), (.0025, a1), (.0020, a1))] for a0, a1 in ((.6 + i * 1, .6 + (i + 1) * 1) for i in range(5))]
    tri = lambda x, y, a, s: [(x + s * math.cos(a + k), y + s * math.sin(a + k)) for k in (0, 2.3, -2.3)]
    z = T + .00147; signs = arc + [rect(-.0125, .0751, .0006, .0027)]
    for s in (-1, 1): signs += [rect(s * .0130, -.0330, .0030, .0006), rect(s * .0130, -.0330, .0006, .0030), rect(s * .0130, -.0440, .0030, .0006)]
    signs += [tri(.0000, -.0580, 0, .0016), rect(-.0137, -.0580, .0006, .0026), rect(-.0123, -.0580, .0006, .0026), rect(.0130, -.0580, .0025, .0025)]
    P.append(mark(signs, z)); P.append(mark([tri(.0088 * math.cos(a), -.0015 + .0088 * math.sin(a), a, .0011) for a in (0, math.pi / 2, math.pi, -math.pi / 2)], T + .00136))
    P.append(box("window", (-.011, L / 2 - .0016, .0055), (.011, L / 2, .0125), "screen-black-gloss", 0, role="dynamic"))
    join("tv-remote", P)
