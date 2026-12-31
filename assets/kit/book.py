"""One hardcover book: cloth case with a rounded spine and joints, and a page block with a hollow fore edge. Used by the three book assets."""
import importlib.util, math
import bmesh, bpy
from mathutils import Matrix, Vector
from bl.common import ROOT, add, harden, join, smooth
_s = importlib.util.spec_from_file_location("covers", ROOT / "materials/book-covers/make.py"); covers = importlib.util.module_from_spec(_s); _s.loader.exec_module(covers)


def book(key, role="shell"):
    """Stands upright on z=0: spine at y=0 facing -Y, pages toward +Y, front cover facing +X, centered on x."""
    h, w, t, left, top = covers.BOOKS[key]; c, W, H = 0.0024, covers.W, covers.H; pl, pt, pw, ph = covers.PLAIN[key]; hx = t / 2
    side = [(hx, w), (hx, w * 0.5), (hx, 0.0115), (hx - 0.0007, 0.0095), (hx - 0.0010, 0.0078), (hx - 0.0006, 0.0060), (hx, 0.0045)]
    arc = [(hx * math.sin(a), 0.0034 * (1 - math.cos(a)) / (1 - math.cos(1.25))) for a in (1.25, 0.95, 0.63, 0.31, 0, -0.31, -0.63, -0.95, -1.25)]; arc = [(x / math.sin(1.25), y) for x, y in arc]
    outer = side + arc + [(-x, y) for x, y in side[::-1]]; inner = [(-hx + c, w), (-hx + c, 0.004), (hx - c, 0.004), (hx - c, w)]; n, k = len(outer), len(outer) + len(inner)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); e = 0.0005
    def ring(z, inset): return [bm.verts.new((x * (1 - inset / hx), y + (inset if 7 <= i < 16 else 0) - (inset if i in (0, n - 1) else 0), z)) for i, (x, y) in enumerate(outer)] + [bm.verts.new((x + (inset if x < 0 else -inset) * -0.0, y - (inset if y == w else 0), z)) for x, y in inner]
    rings = [ring(0, e), ring(e, 0), ring(h - e, 0), ring(h, e)]
    def coord(co, area):
        x, y, z = co
        if area == "back": return ((pl + pw * min(1, y / w)) / W, 1 - (pt + ph * (1 - z / h)) / H)
        return ((left + (t + max(y, 0) if area == "front" else min(max(x + hx, 0), t))) / W, 1 - (top + h - z) / H)
    def quad(vs, area):
        f = bm.faces.new(vs)
        for l in f.loops: l[uv].uv = coord(l.vert.co, area)
    for a, b in zip(rings, rings[1:]):
        for i in range(k): j = (i + 1) % k; area = "front" if i < 6 else "spine" if i < 15 else "back"; quad((a[i], a[j], b[j], b[i]), area)
    for r in (rings[0], rings[-1]): quad(r, "back")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(key); bm.to_mesh(me); bm.free(); case = add(key, me, "book-covers", role=role); harden(case, 50)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); px = hx - c + 0.0001; f = w - 0.0035; m = 8; line = [(-px, 0.0035)] + [(px * (2 * i / m - 1), f - 0.0030 * (1 - (2 * i / m - 1) ** 2)) for i in range(m + 1)] + [(px, 0.0035)]; lo, hi = 0.0032, h - 0.0032
    a, b = ([bm.verts.new((x, y, z)) for x, y in line] for z in (lo, hi)); S = 0.06
    for i in range(len(line) - 1):
        q = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        for l in q.loops: l[uv].uv = (l.vert.co.z / S, l.vert.co.x / S)
    for r in (a[::-1], b):
        q = bm.faces.new(r)
        for l in q.loops: l[uv].uv = (l.vert.co.y / S, l.vert.co.x / S)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("pages"); bm.to_mesh(me); bm.free(); pages = add("pages", me, "paper-pages", role=role); smooth(pages, 40)
    return join(key, [case, pages])


def lying(key, role="shell"):
    """Flat on z=0 with the front cover up and the spine toward -Y, centered."""
    h, w, t = covers.BOOKS[key][:3]; o = book(key, role); o.data.transform(Matrix.Translation((0, -w / 2, t / 2)) @ Matrix(((0, 0, -1, h / 2), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))); return o
