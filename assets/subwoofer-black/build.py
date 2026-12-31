"""Subwoofer: a satin black cabinet with soft edges, a cloth front in a thin reveal, a port at the back, rubber feet."""
import math
import bmesh, bpy
from mathutils import Matrix
from bl.common import *
W, D, H = .25, .36, .38


def soft_box(name, lo, hi, r, mat, seg=5):
    o = box(name, lo, hi, mat, bevel=0); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect="EDGES"); bm.to_mesh(o.data); bm.free(); harden(o, 40); return o


def build():
    y, back = -D / 2, D / 2 - .0125
    parts = [soft_box("cabinet", (-W / 2, y + .010, .014), (W / 2, D / 2 - .0125, H), .012, "plastic-black-satin"),
             soft_box("grille", (-W / 2 + .004, y, .018), (W / 2 - .004, y + .0085, H - .004), .0042, "fabric-speaker-black", 4),
             box("reveal", (-W / 2 + .010, y + .007, .024), (W / 2 - .010, y + .012, H - .010), "rubber-black", 0)]
    port = lathe("port", [(0, -.050), (.026, -.050), (.027, -.004), (.030, .0008), (.034, .0016), (.036, 0)], "rubber-black", 36); port.data.flip_normals(); port.data.transform(Matrix.Translation((0, back, .265)) @ Matrix.Rotation(-math.pi / 2, 4, "X"))
    parts += [port, box("plate", (-.060, back - .001, .060), (.060, back + .0012, .180), "metal-black", .0010)]
    for x in (-.022, .022): k = lathe("knob", [(0, .012), (.006, .012), (.0072, .0108), (.0078, 0)], "plastic-black-satin", 20); k.data.transform(Matrix.Translation((x, back + .0005, .150)) @ Matrix.Rotation(-math.pi / 2, 4, "X")); parts.append(k)
    for sx in (-1, 1):
        for sy in (-1, 1): f = lathe("foot", [(0, 0), (.011, 0), (.0128, .0018), (.0140, .0145)], "rubber-black", 18); f.data.transform(Matrix.Translation((sx * (W / 2 - .032), sy * (D / 2 - .038), 0))); parts.append(f)
    join("subwoofer", parts)
