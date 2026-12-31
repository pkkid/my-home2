"""A spool of printing filament, its axis along z, standing on z = 0. Used by the loose spool and by the filament box."""
import sys
from bl.common import *
from famkit import *

K = "plastic-black-satin"


def flange(R, z0, z1, windows=6, seg=48, hub=0.0275, out=1):
    """A disc with a round hole in the middle and wide windows between its spokes, cut for real."""
    a0, a1 = 0.045, R * 0.80; e = 0.0006; per = seg // windows; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); radii = [hub, a0, a1, R - e]
    P = lambda r, k, z: (r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z); V = {}
    def v(i, k, s): k %= seg; key = (i, k, s); V.setdefault(key, None); V[key] = V[key] or bm.verts.new(P(R if i == 4 else radii[i], k, (z0, z1)[s] if i < 4 else (z0 + e, z1 - e)[s])); return V[key]
    def face(q): bm.faces.new(q)
    open_ = lambda k: (k % per) not in (0, per - 1)
    for k in range(seg):
        for s in (0, 1):
            for i in range(4):
                if i == 1 and open_(k): continue
                q = [v(i, k, s), v(i + 1, k, s), v(i + 1, k + 1, s), v(i, k + 1, s)]; face(q if s else q[::-1])
        face([v(4, k, 0), v(4, k + 1, 0), v(4, k + 1, 1), v(4, k, 1)]); face([v(0, k + 1, 0), v(0, k, 0), v(0, k, 1), v(0, k + 1, 1)])
        if open_(k):
            face([v(1, k, 0), v(1, k + 1, 0), v(1, k + 1, 1), v(1, k, 1)]); face([v(2, k + 1, 0), v(2, k, 0), v(2, k, 1), v(2, k + 1, 1)])
            if not open_(k - 1): face([v(1, k, 1), v(2, k, 1), v(2, k, 0), v(1, k, 0)])
            if not open_(k + 1): face([v(1, k + 1, 0), v(2, k + 1, 0), v(2, k + 1, 1), v(1, k + 1, 1)])
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / 0.2, l.vert.co.y / 0.2)
    me = bpy.data.meshes.new("flange"); bm.to_mesh(me); bm.free(); o = add("flange", me, K); smooth(o, 35); return o


def spool(filament, R=0.100, W=0.066, full=0.90, seg=48):
    t = 0.0032; r = R * full; parts = [flange(R, 0, t, seg=seg), flange(R, W - t, W, seg=seg)]
    parts.append(turned("hub", [(0.0275, 0.001), (0.0275, W - 0.001)][::-1], K, segments=24)); parts.append(turned("core", [(0.0400, t * 0.5), (0.0400, W - t * 0.5)], K, segments=24))
    wind = turned("filament", [(0.041, t + 0.0002), (r - 0.0016, t + 0.0002), (r - 0.0004, t + 0.0010), (r, t + 0.0025), (r + 0.0006, W * 0.35), (r + 0.0002, W * 0.62), (r, W - t - 0.0025), (r - 0.0004, W - t - 0.0010), (r - 0.0016, W - t - 0.0002), (0.041, W - t - 0.0002)], filament, segments=seg, angle=50); parts.append(wind)
    for z in (t + 0.0004, W - t - 0.0004): parts.append(None)
    return [p for p in parts if p]
