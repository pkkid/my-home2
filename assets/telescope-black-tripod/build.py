"""Small refractor on a photo-style alt-azimuth head and an aluminum tripod with its legs almost closed. The tube is tilted down to look out of a window, to the right
(+x). It is modeled almost upright and then turned on the tilt axis of its mount."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from bl.common import *
BLACK, ALU, CHROME, RUBBER = "plastic-black-satin", "metal-aluminum-satin", "metal-chrome-polished", "rubber-black"
UP = 28                                                               # how far the tube looks above level, in degrees
HEAD = .905                                                           # top of the tripod


def along(o, base, axis, spin=0):
    """Puts something built along z onto a line starting at base."""
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(); o.data.transform(Matrix.Translation(base) @ q @ Matrix.Rotation(spin, 4, "Z")); harden(o, 40) if o.get("flat") else None; return o


def strut(name, a, b, w, d, mat, side, bevel=.0014):
    """A flat bar from a to b. side is the direction of its wide face's normal."""
    a, b = Vector(a), Vector(b); z = (b - a).normalized(); y = (Vector(side) - z * Vector(side).dot(z)).normalized(); x = y.cross(z); o = box(name, (-w / 2, -d / 2, 0), (w / 2, d / 2, (b - a).length), mat, bevel)
    m = Matrix((x, y, z)).transposed().to_4x4(); o.data.transform(Matrix.Translation(a) @ m); world_uv(o); harden(o, 40); return o


def knob(at, axis, r=.011, h=.012, mat=BLACK, ridges=14):
    """A ribbed hand knob."""
    prof = [(0, h), (r * .72, h), (r * .92, h * .9), (r, h * .72), (r, h * .15), (r * .9, 0), (0, 0)]; o = lathe("knob", prof, mat, ridges * 2, role="dynamic")
    for v in o.data.vertices:
        if round(math.atan2(v.co.y, v.co.x) / (math.pi / ridges)) % 2 and math.hypot(v.co.x, v.co.y) > r * .95: v.co.x *= .91; v.co.y *= .91
    smooth(o, 30); return along(o, at, axis)


def build():
    P = []
    # ---- tube: a fat capped dew shield on top, narrowing smoothly to the main tube, then the focuser
    ax = Vector((.150, .060, 1)).normalized(); low = Vector((-.012, -.052, .905)); L = .415
    tube_profile = [(0, L), (.0300, L), (.0330, L - .0012), (.0345, L - .0045), (.0348, L - .0160), (.0336, L - .0168), (.0336, L - .0180), (.0352, L - .0190), (.0354, L - .0300), (.0350, L - .0750), (.0336, L - .1000), (.0300, L - .1250), (.0262, L - .1450), (.0244, L - .1600), (.0240, L - .1750), (.0240, .1240), (.0262, .1230), (.0264, .1060), (.0240, .1048), (.0225, .1000), (.0215, .0700), (.0232, .0690), (.0234, .0560), (.0170, .0540), (.0160, .0500), (.0160, .0160), (.0180, .0150), (.0184, .0020), (.0172, 0), (0, 0)]
    P.append(along(lathe("tube", tube_profile, BLACK, 48), low, ax))
    P.append(along(lathe("ring", [(.0243, .2140), (.0251, .2143), (.0251, .2166), (.0243, .2169)], CHROME, 48, role="dynamic"), low, ax))
    P.append(along(lathe("inner-tube", [(.0135, -.014), (.0135, .004)], CHROME, 28, role="dynamic"), low, ax))
    front = Vector((-.12, -1, 0)); front = (front - ax * front.dot(ax)).normalized(); right = ax.cross(front).normalized(); at = lambda t, o=front, r=0.0: low + ax * t + o * r
    # focus knobs on a cross shaft
    for s in (-1, 1): P.append(knob(at(.034, right * s, .020), right * s, .0125, .013))
    P.append(along(lathe("shaft", [(.0032, -.022), (.0032, .022)], CHROME, 12, role="dynamic"), at(.034), right)); P.append(along(box("pinion", (-.012, -.011, 0), (.012, .011, .021), BLACK, .002, role="dynamic"), at(.034), front))
    # star diagonal and eyepiece, looking out to the front
    end = at(-.014); P.append(along(lathe("collar", [(.0150, 0), (.0168, .0008), (.0168, .0090), (.0150, .0098)], BLACK, 32, role="dynamic"), end, ax))
    d = strut("diagonal", end - ax * .030 - front * .013, end - ax * .030 + front * .020, .030, .030, BLACK, ax, .004); P.append(d)
    P.append(along(lathe("neck", [(.0140, -.016), (.0140, .001)], BLACK, 28, role="dynamic"), end, ax))
    P.append(along(lathe("eyepiece", [(.0136, 0), (.0136, .0100), (.0165, .0106), (.0172, .0120), (.0172, .0260), (.0160, .0272), (.0156, .0360), (.0140, .0400), (.0105, .0408), (.0090, .0390), (.0088, .0360), (0, .0356)], BLACK, 32, role="dynamic"), end - ax * .030 + front * .019, front))
    # finder scope on a small bracket, on the left of the tube
    side = (front * .72 - right * .70).normalized(); f0 = at(.108, side, .049)
    P.append(along(lathe("finder", [(0, .1150), (.0118, .1150), (.0118, .1175), (.0134, .1170), (.0136, .1150), (.0136, .0880), (.0110, .0840), (.0084, .0780), (.0084, .0240), (.0104, .0220), (.0106, .0060), (.0096, .0040), (.0090, .0010), (.0070, 0), (.0062, .0030), (0, .0032)], BLACK, 28), f0, ax))
    P.append(along(lathe("finder-ring", [(.0086, .040), (.0150, .040), (.0154, .0410), (.0154, .0490), (.0150, .0500), (.0086, .050)], BLACK, 28, role="dynamic"), f0, ax)); P.append(strut("finder-foot", at(.153, side, .0225), at(.153, side, .0360), .014, .012, BLACK, ax))
    for k in range(3): a = k * 2.094 + .5; P.append(knob(f0 + ax * .045 + (side * math.cos(a) + right * math.sin(a)) * .013, side * math.cos(a) + right * math.sin(a), .0036, .0095, CHROME, 7))
    # ---- mount: clamp around the tube, tilt arm, fork, and the pan head on the tripod
    c = at(.142); tilted = P + [along(lathe("clamp", [(.0242, -.013), (.0288, -.0125), (.0296, -.0115), (.0296, .0115), (.0288, .0125), (.0242, .013)], BLACK, 44, role="dynamic"), c, ax)]
    pan = Vector((0, 0, HEAD)); P.append(lathe("pan-base", [(0, HEAD + .036), (.0200, HEAD + .036), (.0226, HEAD + .0345), (.0230, HEAD + .0200), (.0262, HEAD + .0185), (.0268, HEAD + .0030), (.0250, HEAD + .0010), (.0250, HEAD - .010)], BLACK, 36, role="dynamic"))
    yoke = c + Vector((.004, .044, -.006))
    P.append(strut("yoke", pan + Vector((0, .006, .030)), yoke + Vector((0, 0, .020)), .034, .016, BLACK, (0, 1, 0), .004)); tilted.append(strut("clamp-foot", c + Vector((.002, .024, -.002)), yoke + Vector((0, -.004, 0)), .024, .026, BLACK, (0, 0, 1), .003))
    turn = Matrix.Translation(yoke) @ Matrix.Rotation(math.radians(90 - UP) - math.atan2(ax.x, ax.z), 4, "Y") @ Matrix.Translation(-yoke)
    for o in tilted: o.data.transform(turn)
    P.append(knob(yoke + Vector((0, .006, 0)), (0, 1, 0), .0170, .015)); P.append(knob(pan + Vector((-.022, 0, .010)), (-1, 0, 0), .0095, .016))
    handle = [yoke + Vector((.012, .012, -.010)), yoke + Vector((.030, .034, -.060)), yoke + Vector((.044, .048, -.130))]; P.append(tube("pan-handle", handle, [.0036, .0036, .0036], CHROME, 10, role="dynamic")); P.append(tube("pan-grip", [handle[1] * .25 + handle[2] * .75, handle[2], handle[2] + Vector((.010, .010, -.055))], [.0080, .0095, .0082], RUBBER, 14, role="dynamic"))
    P.append(tilted[-1]); P.append(tilted[-2])
    # ---- tripod
    P.append(lathe("spider", [(0, HEAD - .004), (.0300, HEAD - .004), (.0330, HEAD - .0060), (.0330, HEAD - .0260), (.0290, HEAD - .0300), (.0130, HEAD - .0320), (.0130, HEAD - .0640), (.0110, HEAD - .0660), (0, HEAD - .0660)], BLACK, 36, role="dynamic"))
    P.append(lathe("center-post", [(.0085, HEAD - .060), (.0085, .330), (.0100, .328), (.0100, .312), (.0080, .309), (0, .309)], ALU, 20))
    for k in range(3):
        a = math.radians(-90 + 43 + 120 * k); r = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-r.y, r.x, 0)); hip, toe = r * .036 + Vector((0, 0, HEAD - .020)), r * .1880 + Vector((0, 0, .012)); go = toe - hip; on = lambda q: hip + go * q
        P.append(strut("hinge", hip + Vector((0, 0, .013)) - r * .004, on(.045), .031, .021, BLACK, r, .003))
        for s in (-1, 1): P.append(strut("leg-rail", on(.030) + t * s * .0098, on(.520) + t * s * .0098, .0070, .0150, ALU, r, .0012))      # upper leg: two rails joined by a web
        P.append(strut("leg-web", on(.032), on(.518), .0140, .0026, ALU, r, .0006)); P.append(strut("leg-lock", on(.500), on(.548), .0330, .0215, BLACK, r, .0030)); P.append(knob(on(.524) + t * .0160, t, .0088, .013))
        P.append(strut("leg-lower", on(.300) + r * .0046, on(.955), .0120, .0080, ALU, r, .0012)); P.append(strut("shoe", on(.940), on(.975), .0170, .0140, BLACK, r, .0025))
        foot = lathe("foot", [(0, 0), (.0100, 0), (.0118, .0020), (.0122, .0075), (.0095, .0170), (0, .0180)], RUBBER, 18, role="dynamic"); foot.data.transform(Matrix.Translation(r * .1875)); P.append(foot)
        P.append(strut("brace", Vector((0, 0, .330)) + r * .010, on(.505), .0110, .0024, ALU, (0, 0, 1), .0006)); P.append(strut("brace-clip", Vector((0, 0, .322)) + r * .006, Vector((0, 0, .336)) + r * .020, .012, .010, BLACK, t, .0015))
    for o in P: o["role"] = "shell"
    for o in P:
        if not o.data.uv_layers: world_uv(o)
    o = join("telescope", P); q = [v.co.copy() for v in o.data.vertices]; mid = [(min(c[i] for c in q) + max(c[i] for c in q)) / 2 for i in (0, 1)]
    o.data.transform(Matrix.Translation((-mid[0], -mid[1], 0))); print("tripod center moved by", (-mid[0], -mid[1]))
