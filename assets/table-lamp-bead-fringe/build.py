"""Buffet lamp after the owner's photo: two square steps, a fluted foot, a slim bronze stem with a scalloped dish and a leafy bud, a cream bell
shade with cut corners and braid, a fringe of amber beads, and a fluted finial with a gold tip."""
from bl.common import *
from lampkit import *

DARK, GOLD, CLOTH, BRAID = "metal-bronze-dark", "metal-brass", "fabric-shade-cream", "tape-cream"


def fluted(name, profile, n, mat, per=6, sharp=0.6):
    """A turned part with petals or flutes around it. profile: (radius, z, depth of the flutes as a part of the radius)."""
    m = n * per; bm = bmesh.new(); rows = []
    for r, z, d in profile:
        ring = []
        for k in range(m):
            a = 2 * math.pi * k / m; c = abs(math.cos(n * a / 2)) ** sharp; q = r * (1 - d * (1 - c)); ring.append(bm.verts.new((q * math.cos(a), q * math.sin(a), z)))
        rows.append(ring)
    for a, b in zip(rows, rows[1:]):
        for k in range(m): bm.faces.new((a[k], a[(k + 1) % m], b[(k + 1) % m], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 60); world_uv(o); return o


def fringe(rings, spacing=0.0118):
    """Strings that hang from the lower braid: thin seed beads, a long amber bead halfway, and an amber drop at the end."""
    pts = [Vector(p) for p in rings] + [Vector(rings[0])]; run = [0]
    for a, b in zip(pts, pts[1:]): run.append(run[-1] + (b - a).length)
    n = round(run[-1] / spacing); amber, thread = [], []
    for i in range(n):
        s = run[-1] * i / n; k = max(j for j in range(len(run) - 1) if run[j] <= s); p = pts[k].lerp(pts[k + 1], (s - run[k]) / max(run[k + 1] - run[k], 1e-9)); L = 0.0405 + 0.0018 * math.sin(i * 2.4)
        t = lathe("t", [(0.0009, 0), (0.0009, -L * 0.72)], "piping-brown", segments=4, role="dynamic"); b1 = lathe("b", [(0, -0.0125), (0.0021, -0.0165), (0.0021, -0.0195), (0, -0.0235)], "bead-amber", segments=6, role="dynamic"); b2 = lathe("b", [(0, -L * 0.70), (0.0019, -L * 0.78), (0.0012, -L * 0.88), (0.0027, -L * 0.95), (0, -L)], "bead-amber", segments=6, role="dynamic")
        for o in (t, b1, b2): o.data.transform(Matrix.Translation(p)); smooth(o, 80)
        thread.append(t); amber += [b1, b2]
    fuse("fringe", amber + thread)


def build():
    steps = prism("step", [(0, 0.0735, 0.0735), (0.0015, 0.0750, 0.0750), (0.0125, 0.0750, 0.0750), (0.0145, 0.0732, 0.0732), (0.0150, 0.0610, 0.0610), (0.0165, 0.0605, 0.0605), (0.0275, 0.0605, 0.0605), (0.0295, 0.0588, 0.0588)], DARK, r=0.002, corner=2)
    foot = fluted("foot", [(0.0340, 0.0290, 0.02), (0.0372, 0.0310, 0.05), (0.0378, 0.0345, 0.13), (0.0352, 0.0400, 0.20), (0.0315, 0.0480, 0.22), (0.0280, 0.0580, 0.22), (0.0258, 0.0690, 0.21), (0.0248, 0.0790, 0.18), (0.0225, 0.0860, 0.10), (0.0190, 0.0890, 0)], 12, DARK)
    stem = turned("stem", [(0.0150, 0.0880), (0.0190, 0.0905), (0.0190, 0.0930), (0.0150, 0.0955), (0.0165, 0.1010), (0.0185, 0.1080), (0.0170, 0.1140), (0.0135, 0.1170), (0.0160, 0.1190), (0.0165, 0.1215), (0.0135, 0.1240), (0.0112, 0.1265), (0.0108, 0.1500), (0.0098, 0.3800), (0.0125, 0.3830), (0.0135, 0.3870), (0.0125, 0.3905), (0.0105, 0.3930), (0.0130, 0.4010), (0.0165, 0.4080)], DARK, segments=20, role="dynamic"); smooth(stem, 38); stem.data.flip_normals()      # Blender guesses the outside of this open tube wrong
    dish = fluted("dish", [(0.0160, 0.4070, 0), (0.0290, 0.4105, 0.02), (0.0400, 0.4175, 0.06), (0.0425, 0.4205, 0.08), (0.0420, 0.4215, 0.08), (0.0390, 0.4195, 0.06), (0.0280, 0.4135, 0.02), (0.0140, 0.4115, 0)], 16, DARK, per=4)
    bud = fluted("bud", [(0.0120, 0.4110, 0.05), (0.0190, 0.4170, 0.18), (0.0232, 0.4270, 0.26), (0.0235, 0.4370, 0.28), (0.0205, 0.4480, 0.28), (0.0165, 0.4600, 0.24), (0.0150, 0.4690, 0.14), (0.0172, 0.4750, 0.08), (0.0150, 0.4770, 0)], 7, DARK, per=8, sharp=0.7)
    sleeve = turned("sleeve", [(0.0112, 0.4760), (0.0112, 0.5030), (0.0100, 0.5040)], "enamel-white-warm", segments=18, role="dynamic")
    metal = [steps, foot, stem, dish, bud] + socket((0, 0, 0.545), mat=DARK); bulb("bulb", (0, 0, 0.547), size=0.80, segments=16)
    top = 0.6860; metal += [harp(0.503, top, width=0.040, mat=DARK)] + spider(top, (0.0400, 0.0400), mat=DARK, dip=0.004)
    metal.append(fluted("finial", [(0.0060, top, 0), (0.0095, top + 0.0020, 0.05), (0.0115, top + 0.0080, 0.22), (0.0132, top + 0.0200, 0.26), (0.0150, top + 0.0300, 0.24), (0.0152, top + 0.0325, 0.12), (0.0110, top + 0.0345, 0), (0.0070, top + 0.0365, 0)], 9, DARK))
    fuse("metal", metal)
    tip = turned("tip", [(0.0045, top + 0.0355), (0.0060, top + 0.0375), (0.0072, top + 0.0420), (0.0062, top + 0.0480), (0.0035, top + 0.0560), (0.0014, top + 0.0620), (0, top + 0.0640)], GOLD, segments=16, role="dynamic"); smooth(tip, 60)
    line = curve([(0.5150, 0.1390), (0.5230, 0.1330), (0.5420, 0.1160), (0.5700, 0.0960), (0.6050, 0.0780), (0.6450, 0.0620), (0.6880, 0.0490)], 14); side, corner = 5, 2
    rows = [[(x, y, z) for x, y in outline(w, w, 0.30 * w, side=side, corner=corner, bow=0.03 * w)] for z, w in line]; shell("shade", rows, CLOTH, thick=0.0012, wrap=True, angle=30)
    n = len(rows[0]); per = n // 4; trim = []
    for q in range(4):                                      # a narrow seam on both sides of every cut corner
        for k in (side - 1, side - 1 + corner): trim.append(rod("seam", [Vector(r[k + q * per]) + Vector((r[k + q * per][0], r[k + q * per][1], 0)).normalized() * 0.0004 for r in rows], 0.0013, CLOTH, segments=5))
    def level(z): i = next(j for j in range(len(line) - 1) if line[j + 1][0] >= z - 1e-9); t = (z - line[i][0]) / (line[i + 1][0] - line[i][0]); return [tuple(Vector(a).lerp(Vector(b), t)) for a, b in zip(rows[i], rows[i + 1])]
    for z0, z1 in ((0.5151, 0.5262), (0.6765, 0.6879)):     # braid: a flat tape between two twisted cords
        trim.append(band("tape", [level(z0), level((z0 + z1) / 2), level(z1)], BRAID, out=0.0012, thick=0.0012))
        for z in (z0 + 0.0006, z1 - 0.0006): c = [Vector(p) + Vector((p[0], p[1], 0)).normalized() * 0.0013 for p in level(z)]; trim.append(rod("cord", c + [c[0]], 0.0016, BRAID, segments=6, caps=False))
    fuse("trim", trim); fringe([(x * 1.004, y * 1.004, z - 0.0004) for x, y, z in rows[0]])
