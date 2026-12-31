"""White US wall outlet: two sockets and one screw. Wall at y=0."""
import importlib.util
from bl.common import *

spec = importlib.util.spec_from_file_location("switches", ROOT / "assets/switch-plate-rocker-single/build.py"); sw = importlib.util.module_from_spec(spec); spec.loader.exec_module(sw)


def face(z, grow, y, mat, bevel=0.0006):
    """A socket face: round at the sides, flat above and below."""
    r, flat = 0.0172 + grow, 0.0143 + grow; a0 = math.asin(flat / r); pts = [(r * math.cos(a), r * math.sin(a)) for a in (-a0 + 2 * a0 * i / 9 for i in range(10))]; pts += [(-x, -zz) for x, zz in pts]
    bm = bmesh.new(); L = [[bm.verts.new((x * k, yy, z + zz * k)) for x, zz in pts] for k, yy in ((1, -0.0050), (1, y + bevel), (1 - bevel / r, y))]; n = len(pts)
    for a, b in zip(L, L[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(L[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("face"); bm.to_mesh(me); bm.free(); o = add("face", me, mat); harden(o, 30); world_uv(o); return o


def build():
    parts = [sw.plate(sw.SINGLE), *sw.screw(0, 0, 84)]
    for z in (0.01945, -0.01945):
        parts += [face(z, 0.0004, -0.0055, sw.DARK, 0.0001), face(z, 0, -0.0068, sw.WHITE)]; y0, y1 = -0.00690, -0.0060
        parts += [box("slot", (-0.0071, y0, z - 0.0002), (-0.0056, y1, z + 0.0080), sw.DARK, 0), box("slot", (0.0057, y0, z + 0.0004), (0.0070, y1, z + 0.0074), sw.DARK, 0)]
        pts = [(0.0024 * math.cos(a), 0.0024 * math.sin(a)) for a in (math.pi * i / 8 for i in range(9))] + [(-0.0024, -0.0022), (0.0024, -0.0022)]; bm = bmesh.new(); f = [bm.verts.new((x, y0, z - 0.0078 + zz)) for x, zz in pts]; b = [bm.verts.new((x, y1, z - 0.0078 + zz)) for x, zz in pts]; bm.faces.new(f)
        for i in range(11): bm.faces.new((f[i], f[(i + 1) % 11], b[(i + 1) % 11], b[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("ground"); bm.to_mesh(me); bm.free(); parts.append(add("ground", me, sw.DARK))
    sw.fuse("outlet", parts)
