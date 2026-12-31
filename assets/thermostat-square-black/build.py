"""Small smart thermostat: a glossy black square with very round corners and a domed edge. Screen off."""
from bl.common import *
from lampkit import *


def build():
    S = 0.0425; mid = S; N = 44
    def ring(s, y, e=4.6): return [(math.copysign(abs(math.cos(a)) ** (2 / e), math.cos(a)) * s, y, mid + math.copysign(abs(math.sin(a)) ** (2 / e), math.sin(a)) * s) for a in (2 * math.pi * (i + 0.5) / N for i in range(N))]
    bm = bmesh.new(); L = [[bm.verts.new(p) for p in ring(s, y)] for s, y in ((S - 0.0030, 0.0110), (S - 0.0008, 0.0104), (S, 0.0070), (S, 0.0000), (S - 0.0008, -0.0050), (S - 0.0030, -0.0090), (S - 0.0068, -0.0113), (S - 0.0125, -0.0123), (S - 0.0200, -0.0125))]
    for a, b in zip(L, L[1:]):
        for k in range(N): bm.faces.new((a[k], a[(k + 1) % N], b[(k + 1) % N], b[k]))
    bm.faces.new(L[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("thermostat"); bm.to_mesh(me); bm.free(); o = add("thermostat", me, "screen-black-gloss"); smooth(o, 50); world_uv(o); box("mount", (-0.032, 0.0105, mid - 0.032), (0.032, 0.0125, mid + 0.032), "plastic-black-satin", 0)
