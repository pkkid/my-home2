"""Small oval catch-all tray of satin brass: a flat bed, a low wall that leans out, and a rolled rim. Felt pads below."""
import math
from bl.common import *
W, D, H, N = .230, .140, .020, 72


def ring(bm, inset, z, p=2.25):
    a, b = W / 2 - inset, D / 2 - inset; return [bm.verts.new((a * math.copysign(abs(math.cos(t)) ** (2 / p), math.cos(t)), b * math.copysign(abs(math.sin(t)) ** (2 / p), math.sin(t)), z)) for t in (2 * math.pi * k / N for k in range(N))]


def build():
    R = .0019; cz = H - R; roll = [(R + R * math.cos(math.radians(q)), cz + R * math.sin(math.radians(q))) for q in (10, 50, 90, 130, 170, 210, 250)]                 # over the rim from inside to outside
    prof = [(.0600, .0026), (.0300, .0026), (.0180, .0028), (.0140, .0034), (.0110, .0052), (.0085, .0085), (.0062, .0125), (.0046, .0160)] + roll + [(.0062, .0150), (.0078, .0115), (.0100, .0072), (.0125, .0038), (.0160, .0018), (.0200, .0012), (.0600, .0012)]
    bm = bmesh.new(); L = [ring(bm, i, z) for i, z in prof]
    for a, b in zip(L, L[1:]):
        for k in range(N): bm.faces.new((a[k], b[k], b[(k + 1) % N], a[(k + 1) % N]))
    bm.faces.new(L[0]); bm.faces.new(L[-1][::-1]); me = bpy.data.meshes.new("tray"); bm.to_mesh(me); bm.free(); t = add("tray", me, "metal-brass-satin", role="dynamic"); smooth(t, 50); world_uv(t); P = [t]
    for x in (-.055, .055):
        for y in (-.030, .030):
            o = lathe("pad", [(.0060, .0014), (.0060, .0004), (.0056, 0), (0, 0)], "rubber-black", 14, role="dynamic"); o.data.transform(Matrix.Translation((x, y, 0))); world_uv(o); P.append(o)
    join("tray", P)
