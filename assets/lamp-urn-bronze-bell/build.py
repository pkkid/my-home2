"""Bedside lamp: a wide, dark reddish bronze urn with a gold shoulder, two large double scrolls for handles, and a foot of rubbed gold leaves, under a bell
shade that is wider than deep, of khaki gold cloth with a cream tape at both ends and a seam on every corner."""
from bl.common import *
from lightkit import *
RED, GOLD, DARK = "metal-bronze-urn", "metal-gold-antique", "metal-bronze-dark"
DEEP = .76                                                  # how deep the shade is for its width


def scroll(s):
    """A handle: it leaves the neck, climbs over, curls into itself, and a second, smaller scroll lands on the shoulder of the urn."""
    def spiral(cx, cz, r0, r1, a0, a1, n): return [(cx + (r0 + (r1 - r0) * i / n) * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + (r0 + (r1 - r0) * i / n) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    big = [(.0180, .2340), (.0260, .2440)] + spiral(.0465, .2380, .0215, .0060, 145, -330, 26); low = [(.0652, .2370), (.0668, .2260), (.0654, .2130), (.0628, .2010)] + spiral(.0468, .1905, .0145, .0050, 0, -300, 16); P = []
    for line, a, b in ((big, .0038, .0024), (low, .0036, .0024)):
        n = len(line); o = rod("handle", [(s * x, 0, z) for x, z in line], [b + (a - b) * math.sin(math.pi * min(1, .25 + i / n * .75)) for i in range(n)], RED, segments=8); P.append(o)
        for v in o.data.vertices: v.co.y *= 1.5
        e = line[-1]; P.append(place(lathe("bead", [(0, -.0050)] + [(.0050 * math.cos(math.radians(q)), .0050 * math.sin(math.radians(q))) for q in range(-60, 61, 30)] + [(0, .0050)], GOLD, segments=10, role="dynamic"), (s * e[0], 0, e[1])))
    return P


def fluted(name, prof, mat, lobes, segments=80):
    """A turned part whose outline swells into lobes. prof: (radius, height, how deep the lobes are)."""
    bm = bmesh.new(); L = [[bm.verts.new(((r + d * (abs(math.cos(lobes / 2 * t)) ** .7 - 1)) * math.cos(t), (r + d * (abs(math.cos(lobes / 2 * t)) ** .7 - 1)) * math.sin(t), z + (d * .35 * abs(math.cos(lobes / 2 * t)) if d > .003 else 0))) for t in (2 * math.pi * k / segments for k in range(segments))] for r, z, d in prof]
    for a, b in zip(L, L[1:]):
        for k in range(segments): bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 40); world_uv(o); return o


def build():
    foot = [(.0560, 0, .0022), (.0590, .0014, .0030), (.0596, .0044, .0034), (.0575, .0078, .0034), (.0530, .0104, .0030), (.0500, .0118, .0016), (.0500, .0136, .0010), (.0515, .0160, .0030), (.0500, .0210, .0042), (.0450, .0262, .0044), (.0380, .0312, .0040), (.0310, .0352, .0030), (.0270, .0376, .0014), (.0262, .0392, 0)]
    P = [fluted("foot", foot, GOLD, 16)]
    stem = [(.0262, .0390), (.0278, .0400), (.0284, .0418), (.0276, .0436), (.0240, .0448), (.0196, .0466), (.0166, .0500), (.0152, .0546), (.0150, .0590), (.0160, .0626)]; P.append(turned("stem", stem, RED, segments=40, role="dynamic")); smooth(P[-1], 34)
    knot = [(.0160, .0625), (.0206, .0634), (.0226, .0656), (.0222, .0684), (.0196, .0706), (.0176, .0716), (.0182, .0730), (.0212, .0742), (.0216, .0758), (.0200, .0772)]; P.append(turned("knot", knot, GOLD, segments=40, role="dynamic")); smooth(P[-1], 34)
    belly = [(.0200, .0771), (.0250, .0786), (.0330, .0830), (.0420, .0900), (.0500, .0990), (.0560, .1090), (.0596, .1190), (.0612, .1290), (.0612, .1370), (.0600, .1430)]; P.append(turned("belly", belly, RED, segments=60, role="dynamic")); smooth(P[-1], 60)
    girdle = [(.0600, .1429), (.0622, .1437), (.0630, .1455), (.0622, .1475), (.0600, .1486), (.0590, .1494), (.0588, .1505), (.0560, .1540), (.0510, .1590), (.0452, .1645), (.0400, .1705), (.0360, .1770), (.0336, .1830), (.0330, .1860), (.0342, .1872), (.0346, .1890), (.0336, .1908), (.0310, .1918)]; P.append(turned("shoulder", girdle, GOLD, segments=60, role="dynamic")); smooth(P[-1], 34)
    neck = [(.0310, .1917), (.0272, .1950), (.0238, .2000), (.0216, .2070), (.0206, .2150), (.0206, .2230), (.0218, .2300), (.0242, .2360), (.0254, .2390), (.0246, .2416), (.0214, .2430)]; P.append(turned("neck", neck, RED, segments=48, role="dynamic")); smooth(P[-1], 34)
    lip = [(.0214, .2429), (.0250, .2436), (.0288, .2452), (.0298, .2472), (.0286, .2492), (.0236, .2506), (.0172, .2524), (.0132, .2552), (.0116, .2600), (.0112, .2680), (.0130, .2706), (.0134, .2734), (.0122, .2756), (.0086, .2770)]; P.append(turned("lip", lip, GOLD, segments=44, role="dynamic")); smooth(P[-1], 34)
    for k in range(16):                                     # a row of small leaves standing around the bottom of the urn
        a = 2 * math.pi * k / 16; w = math.pi / 17; pts = [(t, h) for t, h in ((-1, .0795), (-.96, .0860), (-.72, .0935), (-.36, .0995), (0, .1025), (.36, .0995), (.72, .0935), (.96, .0860), (1, .0795))]; r = lambda z: float(np.interp(z, [q[1] for q in belly], [q[0] for q in belly]))
        rim = [Vector(((r(z) + .0002) * math.cos(a + t * w), (r(z) + .0002) * math.sin(a + t * w), z)) for t, z in pts]; spine = [Vector(((r(z) + .0026) * math.cos(a), (r(z) + .0026) * math.sin(a), z)) for z in (.0800, .0845, .0895, .0945, .0995)]
        bm = bmesh.new(); A = [bm.verts.new(p) for p in rim]; B = [bm.verts.new(p) for p in spine]
        for q, idx in ((A[:5], 1), (A[4:][::-1], -1)):
            for i in range(4): f = [q[i], q[i + 1], B[min(i + 1, 4)], B[i]]; bm.faces.new(f if idx > 0 else f[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); c = Vector((math.cos(a), math.sin(a), 0)); bm.normal_update()
        if sum(f.normal.dot(c) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new("leaf"); bm.to_mesh(me); bm.free(); o = add("leaf", me, GOLD, role="dynamic"); smooth(o, 28); P.append(o)
    for s in (-1, 1): P += scroll(s)
    fuse("urn", P)
    zs = .3700; metal = socket((0, 0, zs), mat="metal-brass"); metal.append(turned("stem", [(.0042, .270), (.0042, zs - .040)], DARK, segments=12, role="dynamic")); metal += [harp(.3400, .4990, width=.043, mat="metal-brass")]; bulb("bulb", (0, 0, zs + .002), size=.92)
    top = .4985; metal += spider(top, (.0440, .0440 * DEEP), mat="metal-brass", dip=.003); deep = lambda z, w: w * DEEP
    line = curve([(.2850, .1420), (.2940, .1335), (.3150, .1160), (.3450, .0985), (.3830, .0820), (.4200, .0700), (.4600, .0590), (.5060, .0510)], 16); shade, rows = square_shade(line, "fabric-shade-khaki", r=.0040, side=8, corner=3, depth=deep); m = len(rows[0]); per = m // 4; trim = []
    for q in range(4):                                      # one seam along every corner
        k = 7 + 1 + q * per; trim.append(rod("seam", [Vector(r[(k + 1) % m]) + Vector((r[(k + 1) % m][0], r[(k + 1) % m][1], 0)).normalized() * .0004 for r in rows], .0011, "tape-khaki", segments=5))
    at = lambda zz: next(a[1] + (b[1] - a[1]) * (zz - a[0]) / (b[0] - a[0]) for a, b in zip(line, line[1:]) if a[0] - 1e-6 <= zz <= b[0] + 1e-6); loop = lambda zz, e=0: [(x, y, zz) for x, y in outline(at(zz) + e, at(zz) * DEEP + e, .0040, side=2, corner=3)]
    for zz in ((.2852, .2888, .2925, .2960), (.4955, .4990, .5025, .5058)):   # cream tape folded over both ends, with a soft edge
        trim.append(band("tape", [loop(q) for q in zz], "tape-cream", out=.0013, thick=.0013))
        for q in (zz[0], zz[-1]): c = [Vector(p) for p in loop(q, .0007)]; trim.append(hoop("tape-edge", c, .0013, "tape-cream"))
    fuse("shade-trim", trim)
    fin = [(.0030, .4965), (.0046, .5000), (.0110, .5030), (.0150, .5042), (.0152, .5056), (.0100, .5072), (.0062, .5090), (.0066, .5110), (.0110, .5140), (.0150, .5190), (.0168, .5250), (.0162, .5310), (.0130, .5360), (.0084, .5394), (.0066, .5420), (.0070, .5450), (.0110, .5480), (.0190, .5510), (.0250, .5534), (.0262, .5552), (.0240, .5562), (.0150, .5560), (.0090, .5570), (.0076, .5600), (.0090, .5640), (.0092, .5690), (.0072, .5750), (.0034, .5792), (0, .5800)]
    f = turned("finial", fin, DARK, segments=28, role="dynamic"); smooth(f, 36); metal.append(f); fuse("metal", metal)
