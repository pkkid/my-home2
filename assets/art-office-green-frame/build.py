"""Picture in a wide frame of old dark barn wood: four mitred boards, not quite even, with the picture set deep between them."""
import importlib.util
from bl.common import *
from mathutils import noise

spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)
WOOD = "wood-weathered-umber"; SIDE, BAND, SU, SV = 0.0355, 0.040, 0.24, 0.160


def board(k, W, H, y1):
    """One side of the frame, k: bottom, right, top, left. Its edges wander by a fraction of a millimeter, as sawn old wood does."""
    L = (W if k % 2 == 0 else H) / 2; O = (H if k % 2 == 0 else W) / 2; n = 26; wob = lambda s, q: 0.0005 * noise.noise(Vector((s * 60, q * 7 + k * 13, 3.1))); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rows = []
    prof = [(0.0, 0.0005), (0.0, y1 - 0.0016), (0.0005, y1 - 0.0005), (0.0018, y1), (SIDE * 0.35, y1 + 0.0003), (SIDE * 0.7, y1), (SIDE - 0.0014, y1 - 0.0001), (SIDE - 0.0004, y1 - 0.0007), (SIDE, y1 - 0.002), (SIDE, 0.004)]; run = [0.0]
    for a, b in zip(prof, prof[1:]): run.append(run[-1] + math.dist(a, b))
    for j in range(n + 1):
        t = -1 + 2 * j / n; ring = []
        for (a, y), c in zip(prof, run):
            s = t * (L - a - 0.00025); d = O - a + (wob(s, 1) if a < 0.01 else wob(s, 2) if a > SIDE - 0.003 else 0); z = y + (wob(s, a * 900) * 1.2 if y > 0.005 else 0)
            p = ((s, -z, -d), (d, -z, s), (-s, -z, d), (-d, -z, -s))[k]; ring.append((bm.verts.new(p), ((s + L) / SU + 0.02 * k, (k + 0.05 + 0.9 * min(abs(c - y1 + 0.001) / (SIDE + 0.004), 1)) * BAND / SV)))
        rows.append(ring)
    for A, B in zip(rows, rows[1:]):
        for i in range(len(prof) - 1):
            q = (A[i], B[i], B[i + 1], A[i + 1]); f = bm.faces.new([v for v, _ in q])
            for l, (_, w) in zip(f.loops, q): l[uv].uv = w
    for q in (rows[0], rows[-1]):
        f = bm.faces.new([v for v, _ in q])
        for l, (_, w) in zip(f.loops, q): l[uv].uv = w
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("board"); bm.to_mesh(me); bm.free(); o = add("board", me, WOOD, role="dynamic")
    if sum(p.normal.y * p.area for p in me.polygons if abs(p.normal.y) > 0.8) > 0: me.flip_normals()
    smooth(o, 45); return o


def build():
    W, H, y = 0.203, 0.206, 0.019; w, h = W - 2 * SIDE, H - 2 * SIDE
    parts = [board(k, W, H, y) for k in range(4)] + [kit.picture("picture", w + 0.0006, h + 0.0006, y - 0.0085, "art-office-green-frame", role="dynamic"), kit.slab("backing", W - 0.02, H - 0.02, 0.0012, 0.0035, "cardboard-gray", role="dynamic")]
    kit.finish(parts, "art", "dynamic"); kit.slab("glass", w + 0.0006, h + 0.0006, y - 0.0080, y - 0.0064, "glass-clear", role="glass")
