"""A thin wall sticker of a climbing gecko in red and blue, cut along its outline. An original drawing. Origin: middle of its back, on the wall."""
from kidkit import *


import json


def build():
    P = json.loads((ROOT / "materials/decal-gecko/shape.json").read_text())["outline"]; o = extrude("decal", [(x - 0.081, z - 0.086) for x, z in P], 0.0003, "decal-gecko", "y", -0.0004, role="shell"); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); uv = bm.loops.layers.uv.active
    for f in bm.faces:
        for l in f.loops: l[uv].uv = ((l.vert.co.x + 0.081) / 0.17, (l.vert.co.z + 0.086) / 0.17)
    bm.to_mesh(o.data); bm.free()
