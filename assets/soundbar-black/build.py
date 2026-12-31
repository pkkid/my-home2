"""Soundbar: a long bar wrapped in speaker cloth, satin caps on both ends, a small button deck on top."""
import math
import bmesh, bpy
from bl.common import *
D, H = .090, .060


def outline(inset=0.0, foot=.004):
    """Cross section in y and z, a rounded rectangle, softer at the front top."""
    pts = []
    for cy, cz, a0, r in ((-D / 2, foot, 180, .010), (D / 2, foot, 270, .006), (D / 2, H, 0, .012), (-D / 2, H, 90, .020)):
        sy, sz = (1 if cy < 0 else -1), (1 if cz < H / 2 else -1)
        for i in range(7): a = math.radians(a0 + 15 * i); pts.append((cy + sy * r + (r - inset) * math.cos(a), cz + sz * r + (r - inset) * math.sin(a)))
    return pts


def bar(name, stations, mat):
    """Outlines at several x positions, joined into a skin. stations: (x, inset)."""
    bm = bmesh.new(); rings = [[bm.verts.new((x, y, z)) for y, z in outline(i)] for x, i in stations]; n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); harden(o, 40); return o


def build():
    parts = [bar("cloth", [(-.5285, .0014), (-.5275, .0002), (.5275, .0002), (.5285, .0014)], "fabric-speaker-black")]
    for s in (-1, 1): parts.append(bar("cap", [(s * x, i) for x, i in ((.5290, .0012), (.5298, 0), (.5470, 0), (.5492, .0009), (.5500, .0028))][::s], "plastic-black-satin"))
    parts.append(box("deck", (-.055, -.006, H - .0012), (.055, .020, H + .0006), "plastic-black-satin", .0006))
    for i in range(4): parts.append(box("button", (-.043 + i * .024, .0025, H + .0002), (-.029 + i * .024, .0115, H + .0012), "rubber-black", .0004))
    for x in (-.42, .42): parts.append(box("foot", (x - .035, -.030, 0), (x + .035, .034, .0042), "rubber-black", .001))
    parts.append(box("ports", (-.09, D / 2 - .0006, .016), (.09, D / 2 + .0002, .034), "rubber-black", 0))
    join("soundbar", parts)
