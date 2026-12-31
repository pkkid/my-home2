"""Upright piano in polished black. The big faces are single flat polygons and only their edges are rounded, because
black lacquer shows every bend. x runs from the lowest key to the highest, the player sits at -y."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from bl.common import *

LACQUER, BRASS, WHITE, BLACK = "lacquer-black-gloss", "metal-brass-polished", "plastic-ivory-gloss", "plastic-black-satin"
SIDE, INNER = 0.7475, 0.6995                 # half width of the case, and between the arms
KEY_TOP, KEY_FRONT = 0.745, -0.276
HINGE = Vector((0, -0.121, 0.809)); TILT = math.radians(34)          # the fallboard folds back from here


def rounded(points, seg=4):
    """Turns (y, z, radius) corners into an outline with real rounding."""
    out = []; n = len(points)
    for i in range(n):
        a, b, c = (Vector(points[(i + k) % n][:2]) for k in (-1, 0, 1)); r = points[i][2] if len(points[i]) > 2 else 0
        if not r: out.append(tuple(b)); continue
        u, v = (a - b).normalized(), (c - b).normalized(); half = math.acos(max(-1, min(1, u.dot(v)))) / 2; d = r / math.tan(half)
        mid = b + (u + v).normalized() * (r / math.sin(half)); p, q = b + u * d - mid, b + v * d - mid; turn = p.angle_signed(q)
        for k in range(seg + 1): t = -turn * k / seg; out.append((mid.x + p.x * math.cos(t) - p.y * math.sin(t), mid.y + p.x * math.sin(t) + p.y * math.cos(t)))
    return out


def prism(name, outline, x0, x1, mat, bevel=0.0015, segments=2, **kw):
    """An outline in y and z, drawn out along x, with every edge eased."""
    bm = bmesh.new(); a, b = ([bm.verts.new((x, y, z)) for y, z in outline] for x in (x0, x1)); n = len(a)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        sharp = [e for e in bm.edges if e.calc_face_angle(0) > math.radians(40)]
        bmesh.ops.bevel(bm, geom=sharp, offset=bevel, segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); harden(o, 40); return o


def tilted(o, pivot, angle):
    """Leans something back around a line along x."""
    o.data.transform(Matrix.Translation(pivot) @ Matrix.Rotation(-angle, 4, "X")); o.data.update(); harden(o, 40); return o


def rod(name, x0, x1, y, z, r, mat, segments=8):
    bm = bmesh.new(); rings = [[bm.verts.new((x, y + r * math.cos(a), z + r * math.sin(a))) for a in (2 * math.pi * i / segments for i in range(segments))] for x in (x0, x1)]
    for i in range(segments): bm.faces.new((rings[0][i], rings[1][i], rings[1][i - 1], rings[0][i - 1]))
    bm.faces.new(rings[0]); bm.faces.new(rings[1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 50); return o


def long_hinge(x, y, z, r, step):
    """A continuous hinge: knuckle after knuckle with a hairline between them."""
    n = round(2 * x / step); w = 2 * x / n
    return [rod("knuckle", -x + i * w + 0.0006, -x + (i + 1) * w - 0.0006, y, z, r, BRASS) for i in range(n)]


# ---------------------------------------------------------------- the keyboard

PITCH = 0.0235; NOTES = "C C# D D# E F F# G G# A A# B".split()
SHARP = {"C#": 21.15, "D#": 49.35, "F#": 70.5 + 20.15, "G#": 70.5 + 47.0, "A#": 70.5 + 73.85}      # middle of each black key, in mm from the front corner of C


def keyboard():
    """88 keys, one by one: the 21st key of a full octave run is the lowest, A, and the last is C."""
    x0 = -26 * PITCH; whites, blacks = [], []                       # 52 white keys, centered
    first_c = x0 + 2 * PITCH - 7 * PITCH                              # C below the lowest A
    for i in range(88):
        octave, note = divmod(i + 9, 12); name = NOTES[note]; c = first_c + octave * 7 * PITCH
        if "#" in name: blacks.append(c + SHARP[name] / 1000)
        else: whites.append(c + "CDEFGAB".index(name) * PITCH)
    BACK, NOTCH = KEY_FRONT + 0.163, KEY_FRONT + 0.0505               # hidden end, and where the black keys begin
    bm = bmesh.new()
    for i, x in enumerate(whites):
        l, r = x + 0.00045, x + PITCH - 0.00045; half = 0.0055 + 0.0011
        cut_l = max([b + half for b in blacks if b < x + PITCH / 2 and b + half > l] or [l]); cut_r = min([b - half for b in blacks if b > x + PITCH / 2 and b - half < r] or [r])
        q = 0.0012; pts = [(l + q, KEY_FRONT), (r - q, KEY_FRONT), (r - q * .3, KEY_FRONT + q * .3), (r, KEY_FRONT + q)]
        if cut_r < r: pts += [(r, NOTCH), (cut_r, NOTCH)]
        pts += [(cut_r, BACK), (cut_l, BACK)]
        if cut_l > l: pts += [(cut_l, NOTCH), (l, NOTCH)]
        pts += [(l, KEY_FRONT + q), (l + q * .3, KEY_FRONT + q * .3)]
        cx, n = (l + r) / 2, len(pts)
        def ring(z, inset):                                          # each ring a little smaller, which rounds the top edge
            out = []
            for k, (px, py) in enumerate(pts):
                a, b = Vector(pts[k - 1]), Vector(pts[(k + 1) % n]); p = Vector((px, py)); d1, d2 = (p - a).normalized(), (b - p).normalized(); n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x)); m = (n1 + n2).normalized()
                p = p + m * inset / max(0.4, m.dot(n1)); out.append(bm.verts.new((p.x, p.y, z)))
            return out
        lip = 0.0012                                                  # the top overhangs the front of the key a little
        low = ring(KEY_TOP - 0.021, 0.0); rings = [low, ring(KEY_TOP - 0.0009, 0), ring(KEY_TOP - 0.00026, 0.00026), ring(KEY_TOP, 0.0009)]
        for a, b in zip(rings, rings[1:]):
            for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        bm.faces.new(rings[-1])
    me = bpy.data.meshes.new("keys-white"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); w = add("keys-white", me, WHITE, role="dynamic"); harden(w, 60)
    bm = bmesh.new()
    for x in blacks:
        y0, y1, z0, z1 = NOTCH + 0.0012, BACK, KEY_TOP - 0.012, KEY_TOP + 0.0118
        bot = [bm.verts.new(p) for p in ((x - .0055, y0, z0), (x + .0055, y0, z0), (x + .0055, y1, z0), (x - .0055, y1, z0))]
        top = [bm.verts.new(p) for p in ((x - .0046, y0 + .0062, z1 - .0006), (x + .0046, y0 + .0062, z1 - .0006), (x + .0046, y1, z1), (x - .0046, y1, z1))]
        faces = [bm.faces.new(top)] + [bm.faces.new((bot[k], bot[(k + 1) % 4], top[(k + 1) % 4], top[k])) for k in range(4)]
        soft = [e for e in {e for v in top[:2] for e in v.link_edges} | set(top[2].link_edges) | set(top[3].link_edges) if not all(abs(v.co.y - y1) < 1e-6 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=soft, offset=0.0014, segments=3, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new("keys-black"); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); b = add("keys-black", me, BLACK, role="dynamic"); harden(b, 70)


# ---------------------------------------------------------------- brass

def pedal(x):
    """A shoe-shaped brass lever: narrow at the slot, wide and round at the toe, dipping a little to the front."""
    path = [(-0.036, .0130, .078, .0044), (-0.066, .0132, .079, .0045), (-0.088, .0152, .0785, .0046), (-0.106, .0196, .077, .0047), (-0.122, .0236, .075, .0048), (-0.138, .0250, .0722, .0048), (-0.152, .0243, .0695, .0046), (-0.163, .0205, .0670, .0040), (-0.1692, .0130, .0650, .0030), (-0.1710, .0045, .0642, .0016)]
    bm = bmesh.new(); rings = []
    for y, w, z, t in path:                                           # flat top, rounded edges
        prof = [(-1, 0), (-.93, .62), (-.78, 1), (0, 1.08), (.78, 1), (.93, .62), (1, 0), (.86, -.8), (0, -1), (-.86, -.8)]
        rings.append([bm.verts.new((x + w * a, y, z + t * b)) for a, b in prof])
    for a, b in zip(rings, rings[1:]):
        for i in range(10): bm.faces.new((a[i], a[i - 1], b[i - 1], b[i]))
    bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("pedal"); bm.to_mesh(me); bm.free(); o = add("pedal", me, BRASS, role="dynamic"); smooth(o, 55); return o


def caster(x, y):
    wheel = lathe("wheel", [(0, -.0085), (.0095, -.0085), (.0126, -.0070), (.0135, -.0045), (.0135, .0045), (.0126, .0070), (.0095, .0085), (0, .0085)], BRASS, segments=20, role="dynamic")
    wheel.data.transform(Matrix.Translation((x, y, .0135)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    fork = [box("fork", (x + s * .0125 - .0015, y - .009, .010), (x + s * .0125 + .0015, y + .009, .0285), BRASS, bevel=.0008, role="dynamic") for s in (-1, 1)]
    plate = box("plate", (x - .020, y - .022, .0278), (x + .020, y + .022, .0308), BRASS, bevel=.0008, role="dynamic")
    return [wheel, *fork, plate]


def build():
    L = []
    for s in (-1, 1):
        span = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
        L.append(prism("side", rounded([(-.050, .030), (.300, .030), (.300, 1.1865), (-.050, 1.1865, .004)]), *span(SIDE - .030, SIDE), LACQUER, .0022, 3))
        arm = rounded([(-.0495, .600), (-.305, .600, .004), (-.305, .789, .013), (-.150, .800, .030), (-.0495, .888, .003)], 5)
        L.append(prism("arm", arm, *span(INNER, SIDE + .0004), LACQUER, .0024, 3))
        L.append(prism("cheek", rounded([(-.124, .641), (-.2765, .641), (-.2765, .7365, .003), (-.124, .7365)]), *span(.6140, INNER - .0006), LACQUER, .0016))
        # toe block, plinth, and a straight leg that thins a little toward the floor
        L.append(prism("toe", rounded([(-.0495, .031), (-.293, .031), (-.293, .083, .004), (-.250, .100, .006), (-.0495, .100)]), *span(SIDE - .062, SIDE), LACQUER, .0022, 3))
        cx = s * (SIDE - .031)
        L.append(box("plinth", (cx - .0275, -.2865, .0985), (cx + .0275, -.2315, .1125), LACQUER, .0025))
        leg = box("leg", (cx - .0240, -.283, .112), (cx + .0240, -.235, .6005), LACQUER, .0025)
        for v in leg.data.vertices:
            k = 1 - .11 * max(0, 1 - (v.co.z - .112) / .488); v.co.x = cx + (v.co.x - cx) * k; v.co.y = -.259 + (v.co.y + .259) * k
        harden(leg, 40); L.append(leg)
        L.append(box("leg-head", (cx - .0275, -.2865, .588), (cx + .0275, -.2315, .6005), LACQUER, .0025))
    # keybed and key slip
    L.append(prism("keybed", rounded([(-.047, .600), (-.3005, .600, .003), (-.3005, .6420, .006), (-.047, .6420)]), -INNER + .0006, INNER - .0006, LACQUER, 0))
    L.append(prism("key-slip", rounded([(-.2795, .6424), (-.2950, .6424), (-.2950, .7240, .005), (-.2795, .7240, .002)]), -INNER + .0006, INNER - .0006, LACQUER, 0))
    # below the keys: a large plain panel, and the rail the pedals come through
    L.append(box("knee-panel", (-SIDE + .0320, -.040, .1160), (SIDE - .0320, -.020, .5990), LACQUER, .0020))
    rail = box("pedal-rail", (-SIDE + .0310, -.047, .0310), (SIDE - .0310, -.022, .1135), LACQUER, .0020)
    for x in (-.075, 0, .075): cut(rail, (x - .0175, -.06, .0560), (x + .0175, -.01, .0960))
    harden(rail, 40); L.append(rail)
    # upper panel, set back behind the case front, and the lid
    L.append(box("upper-panel", (-SIDE + .0325, -.018, .9450), (SIDE - .0325, 0, 1.1850), LACQUER, .0020))
    L.append(prism("lid-back", rounded([(.0790, 1.1880, .001), (.3050, 1.1880, .002), (.3050, 1.2100, .004), (.0790, 1.2100, .001)]), -.765, .765, LACQUER, .0030, 3))
    L.append(prism("lid-front", rounded([(.0730, 1.1880, .001), (.0730, 1.2100, .001), (-.0780, 1.2100, .0085), (-.0780, 1.1880, .004)][::-1], 5), -.765, .765, LACQUER, .0030, 3))
    # fallboard, opened: name strip, hinge, leaning panel, and the rail along its top
    L.append(prism("name-strip", rounded([(-.100, .7620), (-.1370, .7620, .003), (-.1360, .7700, .003), (-.1245, .8055, .003), (-.100, .8055)]), -INNER + .0015, INNER - .0015, LACQUER, 0))
    face = prism("fallboard", rounded([(.0020, .0040, .001), (.0020, .1560, .001), (.0160, .1560, .001), (.0160, .0040, .001)][::-1]), -INNER + .0030, INNER - .0030, LACQUER, 0); L.append(tilted(face, HINGE, TILT))
    L.append(prism("fallboard-rail", rounded([(-.0480, .9400, .004), (-.0480, .9605, .0075), (-.0185, .9605, .001), (-.0185, .9400, .001)][::-1], 4), -INNER + .0010, INNER - .0010, LACQUER, 0))
    L.append(box("behind-fallboard", (-INNER + .001, -.0990, .6430), (INNER - .001, -.0200, .8000), LACQUER, 0))      # closes the hollow under the panel
    # music shelf: folded out of the fallboard, square to a leaning book
    d = Vector((0, math.sin(TILT), math.cos(TILT))); n = Vector((0, -d.z, d.y)); foot = HINGE + d * .0640 + n * -.002
    lean = math.radians(11.5); shelf = box("shelf", (-.420, -.0310, -.0100), (.420, .0030, 0), LACQUER, .0020)
    for v in shelf.data.vertices:                                     # ends cut at a slant
        if v.co.y < -.015: v.co.x -= math.copysign(.013, v.co.x)
    lip = box("shelf-lip", (-.405, -.0310, -.0015), (.405, -.0270, .0035), LACQUER, .0014)
    for o in (shelf, lip): L.append(tilted(o, foot, lean))
    felt = [box("key-felt", (-.6140, KEY_FRONT + .004, .700), (.6140, -.1000, .7110), "rubber-black", 0)]
    # the back: five posts and a dark board
    L.append(box("back-board", (-SIDE + .0305, .2400, .0600), (SIDE - .0305, .2500, 1.1800), BLACK, 0))
    L.append(box("bottom-board", (-SIDE + .0305, -.0215, .0320), (SIDE - .0305, .2990, .0600), BLACK, 0))
    for x in (-.60, -.30, 0, .30, .60): L.append(box("post", (x - .035, .2502, .0605), (x + .035, .2990, 1.1300), BLACK, .003))
    L.append(box("top-beam", (-SIDE + .0310, .2502, 1.1000), (SIDE - .0310, .2985, 1.1850), BLACK, .003))
    case = join("piano-case", L)
    felt[0].name = "key-felt"; felt[0]["role"] = "dynamic"
    keyboard()

    B = long_hinge(INNER - .004, HINGE.y - .0010, HINGE.z + .0005, .0030, .030)
    B += long_hinge(.762, .0760, 1.2080, .0019, .050)
    B.append(box("lid-leaf", (-.762, .0722, 1.2094), (.762, .0798, 1.2101), BRASS, 0, role="dynamic"))
    for s in (-1, 1):                                                 # end plates of the fallboard, and the two shelf hinges
        x = s * (INNER - .0085); end = box("end-plate", (x - .0052, -.0010, .0060), (x + .0052, .0040, .0520), BRASS, .0012, role="dynamic"); B.append(tilted(end, HINGE, TILT))
        leaf = box("shelf-hinge", (s * .310 - .0175, .0004, .0720), (s * .310 + .0175, .0040, .0865), BRASS, .0008, role="dynamic"); B.append(tilted(leaf, HINGE, TILT))
        for y in (-.270, .268): B += caster(s * (SIDE - .031), y) if y < 0 else caster(s * (SIDE - .045), y)
    B.append(box("lock-plate", (-.0200, -.2925, .7232), (.0200, -.2825, .7246), BRASS, .0005, role="dynamic"))
    key = lathe("keyhole", [(0, .0005), (.0022, .0005), (.0026, .0016), (.0058, .0016), (.0068, .0008), (.0068, 0)], BRASS, segments=20, role="dynamic"); key.data.transform(Matrix.Translation((0, -.2950, .6950)) @ Matrix.Rotation(math.pi / 2, 4, "X")); B.append(key)
    slot = box("key-slot", (-.0011, -.2962, .6905), (.0011, -.2955, .6985), "rubber-black", 0, role="dynamic"); B.append(slot)
    B += [pedal(x) for x in (-.075, 0, .075)]
    join("piano-brass", B)
