"""Round towel bars and paper holders on turned posts, in several metals. The wall is at y = back; the bar's middle is at y=0, z=mid."""
from bathkit import *


def post(x, back, z, metal, reach=None, ball=True, side=1):
    """Stepped round plate, a waisted stem, and a knuckle with small beads through which the bar runs."""
    L = back; p = turned("post", [(0.0265, 0), (0.0270, 0.0020), (0.0268, 0.0045), (0.0235, 0.0062), (0.0228, 0.0080), (0.0236, 0.0092), (0.0225, 0.0112), (0.0170, 0.0145), (0.0125, 0.0195), (0.0098, 0.0270), (0.0092, L - 0.022), (0.0112, L - 0.0175), (0.0112, L - 0.0150), (0.0094, L - 0.0135), (0.0100, L - 0.0110), (0.0128, L - 0.0060), (0.0136, L), (0.0128, L + 0.0060), (0.0098, L + 0.0105), (0.0050, L + 0.0128), (0, L + 0.0133)], metal, segments=28, at=(x, back, z), toward=(0, -1, 0)); out = [p]
    if ball: out.append(turned("bead", [(0.0082, 0.008), (0.0086, 0.0135), (0.0068, 0.0152), (0.0058, 0.0165), (0.0072, 0.0182), (0.0092, 0.0215), (0.0094, 0.0245), (0.0078, 0.0280), (0.0045, 0.0300), (0, 0.0305)], metal, segments=20, at=(x, 0, z), toward=(side, 0, 0)))
    return out


def bar(width, back, z, metal, ball=0.0305, r=0.0075):
    """width: over everything, from bead to bead."""
    x = width / 2 - ball; parts = [turned("bar", [(r, -x), (r, x)], metal, segments=20, at=(0, 0, z), toward=(1, 0, 0))]
    for s in (-1, 1): parts += post(s * x, back, z, metal, side=s)
    return fuse("bar", parts, "shell" if width > 0.25 else "dynamic")


def hung(name, mat, hem=None, **kw):
    """Towel as one object, with a flat woven strip at its lower edges."""
    o = towel(name, mat=[mat, hem] if hem else mat, **kw)
    return fuse(name, o, "shell")


def paper(width, z, back, metal, seed=1, r=0.052, length=0.105):
    """Two posts, a spindle, and a full roll with a loose end hanging down behind."""
    x = width / 2 - 0.018; parts = []
    for s in (-1, 1): parts += post(s * x, back, z, metal, side=s, ball=True)
    parts.append(turned("spindle", [(0.0062, -x), (0.0062, x)], metal, segments=16, at=(0, 0, z), toward=(1, 0, 0))); return fuse("holder", parts, "dynamic")


def roll(z, y=0.0, r=0.052, length=0.102, core=0.0205, drop=0.0125):
    """Tissue paper: a slightly uneven roll that hangs on the spindle by its cardboard core."""
    zz = z - drop; L = length / 2; n = 48; rows = []
    prof = [(core, -L), (core + 0.004, -L - 0.0003), (r * 0.7, -L + 0.0004), (r - 0.0020, -L), (r - 0.0004, -L + 0.0012), (r, -L + 0.004), (r + 0.0003, 0), (r, L - 0.004), (r - 0.0004, L - 0.0012), (r - 0.0020, L), (r * 0.7, L - 0.0004), (core + 0.004, L + 0.0003), (core, L)]
    for q, x in prof: rows.append([(x, y + (q + (0.0006 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, x * 20))) if q > r * 0.9 else 0)) * math.cos(a), zz + q * math.sin(a)) for a in (2 * math.pi * i / n for i in range(n))])
    o = loft("roll", rows, "paper-tissue", role="dynamic", angle=50); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); world_uv(o)
    if sum((p.center - Vector((p.center.x, y, zz))).dot(p.normal) for p in o.data.polygons if (p.center - Vector((p.center.x, y, zz))).length > r * 0.9) < 0: o.data.flip_normals()
    smooth(o, 50); c = loft("core", [[(x, y + q * math.cos(a), zz + q * math.sin(a)) for a in (2 * math.pi * i / 28 for i in range(28))] for q, x in ((core + 0.0002, -L + 0.0002), (core - 0.0010, -L), (core - 0.0010, L), (core + 0.0002, L - 0.0002))], "cardboard-gray", role="dynamic")
    if sum((p.center - Vector((p.center.x, y, zz))).dot(p.normal) for p in c.data.polygons) > 0: c.data.flip_normals()
    tail = sheet("tail", [[(-L + 0.0008 + (length - 0.0016) * i / 6, y + (r + 0.0011) * math.cos(a) + 0.004 * max(0, -a / 0.6) ** 2 * 0, zz + (r + 0.0011) * math.sin(a)) for i in range(7)] for a in (math.radians(d) for d in range(-28, 61, 11))], "paper-tissue", thick=0.0004, role="dynamic")
    return fuse("roll", [o, c, tail], "dynamic")
