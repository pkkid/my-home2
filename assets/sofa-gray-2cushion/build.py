"""Two-seat sofa in gray chenille tweed: T-shaped seat cushions that wrap in front of the arms, loose boxed back cushions,
rolled arms with pleated fronts around a welted panel, a plain straight back, and short tapered feet.

Cushion covers are cut a little larger than their filling and settled as cloth, so creases and puckers come out by themselves."""
import math, os
import numpy as np
from bl.common import *
from mathutils import Matrix, Vector
import cushionkit as soft
from cushionkit import wobble

CLOTH, WOOD = "fabric-sofa-gray", "wood-espresso"
X, FRONT, BACK = 1.025, -0.447, 0.4725           # side panel, front rail, rear
FOOT, RAIL = 0.066, 0.285                        # underside and top of the front rail
ARM_FRONT, ARM_X, ARM_Z, ARM_R = -0.302, 0.950, 0.500, 0.100
ONLY = os.environ.get("ONLY", "")                # for quick tries: a list of parts to build


def seat(side):
    """side -1 left, 1 right."""
    s = side; inner, outer, arm = 0.004, 1.036, 0.843
    ring = [(s * inner, 0.292, .02), (s * inner, -0.458, .035), (s * outer, -0.452, .045), (s * outer, -0.312, .02), (s * arm, -0.312, .012), (s * arm, 0.292, .02)]
    if s > 0: pass
    else: ring = ring[::-1]
    bow = lambda p: (p.x, p.y - (0.010 * max(0, math.cos((abs(p.x) - .52) / .52 * math.pi / 2)) if p.y < -.35 else 0))
    ring = soft.outline(ring, 0.012, bow); mid = Vector((s * 0.45, -0.12))
    def place(x, y, k, d):
        ear = max(0, (abs(x) - .80) / .23) * max(0, -(y + .25) / .2)                    # the ear in front of the arm hangs a little
        top = 0.428 - 0.014 * ear + wobble((x, y, 0), .25, .006, 3 + s); bot = RAIL + 0.004
        r = Vector(((x - mid.x) / .60, (y - mid.y) / .42)).length
        crown = 0.026 * (1 - math.exp(-d / .030)) + 0.020 * max(0, 1 - r * r) ** .8 - .006 * math.exp(-((x - mid.x) ** 2 + (y + .10) ** 2) / .03)
        if k == 0: return x, y, top + crown + wobble((x, y, 1), .16, .004, s)
        if k == 1: return x, y, bot - (0.0 if y > -.42 else 0.004)
        return x, y, top + (bot - top) * k
    o, up, low, dist = soft.cushion("seat", ring, place, CLOTH, step=0.0115, band=8, uv_shift=(.17 * s, .05), bulge=.011)
    n = len(ring); co = soft.points(o); h = np.full(len(co), .16); h[up] = .30; m = len(dist); h[m:2 * m] = 1; h[low] = 1; h[2 * m:] = .22
    h[(co[:, 1] > .12)] = 1                                                             # under the back cushion
    z = np.ones(len(co)); z[up] = 0; z[low] = 0; z[:m] = np.where(np.arange(m) < n, 0, 1)
    soft.settle(o, 45, quality=6, hold=h, hold_strength=6, slack=z, slack_amount=.030, pressure=.35, gravity=.3, tension=25, bend=.12, self_hit=.004)
    soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o)
    seen = lambda ring_, lowest: [i for i in ring_ if co[i][1] < .1 and (lowest or not (abs(co[i][0]) < .02 and co[i][1] > -.40)) and not (lowest and (co[i][1] > -.33 or abs(co[i][0]) < .02))]
    parts = [soft.welt("w", *order(seen(up, 0), co, nr), CLOTH, closed=False), soft.welt("w", *order(seen(low, 1), co, nr), CLOTH, closed=False)]
    soft.reduce(o, 2700, hide=lambda c, n_: n_.z < -.7 and c.z < .31 or c.y > .288 or abs(c.x) < .02 and c.y > -.30 and c.z < .39 or abs(c.x) > .83 and c.y > -.28 and c.z < .40)
    return [o] + parts


def order(ids, co, nr):
    """Point numbers of a seam with a gap in it, starting after the gap."""
    ids = list(ids); cut_ = max(range(len(ids)), key=lambda i: np.linalg.norm(co[ids[i]] - co[ids[i - 1]])); ids = ids[cut_:] + ids[:cut_]; return co[ids], nr[ids]


def back(side):
    s = side; w, h, t = 0.428, 0.424, 0.160; lean = math.radians(15.5); base = Vector((s * 0.432, 0.166, 0.458)); rnd = .03
    ring = soft.outline([(-w, 0, .035), (w, 0, .035), (w, h, rnd), (-w, h, rnd)], .0115)
    up_, front_ = Vector((0, math.sin(lean), math.cos(lean))), Vector((0, -math.cos(lean), math.sin(lean)))
    def place(x, v, k, d):
        a, b = x / w, v / h
        dome = (1 - abs(a) ** 3.4) * (1 - abs(2 * b - 1) ** 2.2); belly = .72 + .42 * math.exp(-((b - .38) / .32) ** 2)
        crown = (.030 * (1 - math.exp(-d / .030)) + .080 * dome * belly)
        sag = .016 * math.exp(-((a - .12 * s) / .5) ** 2) * b ** 2 + wobble((x, v, 5 + s), .19, .016, s) * b                 # the top seam dips in the middle
        slump = .012 * abs(a) ** 6 * b                                                                                       # and the top corners fall forward
        half = t / 2 * (1 - .10 * b); off = {0: half + crown, 1: -half - crown * .55}.get(k, half * (1 - 2 * k))
        over = min(1, max(0, (v - .10) / .13)); x += s * .042 * over * over * (3 - 2 * over) * max(0, s * a) ** 1.5               # above the arm it spreads out over the roll
        q = base + Vector((x, 0, 0)) + up_ * (v - sag + (.012 * math.sin(math.pi * k) * b if 0 < k < 1 else 0)) + front_ * (off + slump + wobble((x, v, 9 * s), .15, .005, 4))
        rest = .30 + .095 * min(1, max(0, (q.z - .42) / .352)) - .003 + max(0, q.z - .765) * 1.2                             # it leans on the frame behind it
        q.y = min(q.y, rest); return q
    o, fr, re, dist = soft.cushion("back", ring, place, CLOTH, step=0.0115, band=10, uv_shift=(.23 * s + .1, .11), bulge=.026)
    co = soft.points(o); n, m = len(ring), len(dist); e = np.array(dist); H = np.full(len(co), .13); H[:m] = .10 + .05 * (e < .03); H[fr] = .17; H[re] = .4; H[m:2 * m] = np.where(e < .02, .3, .6); H[co[:, 2] < .475] = .5
    z = np.ones(len(co)); z[fr] = 0; z[re] = 0; z[2 * m:] = .8
    soft.settle(o, 50, quality=6, hold=H, hold_strength=6, slack=z, slack_amount=.076, pressure=.26, gravity=1.0, tension=25, bend=.10, self_hit=.004)
    soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o)
    a = [i for i in fr if co[i][2] > .455]; b = [i for i in re if co[i][2] > .60]
    parts = [soft.welt("w", *order(a, co, nr), CLOTH, closed=False), soft.welt("w", *order(b, co, nr), CLOTH, closed=False, longest=.07)]
    soft.reduce(o, 2900, hide=lambda c, n_: n_.z < -.75 and c.z < .468 or n_.y > .6 and c.z < .66)
    return [o] + parts


def arm_profile():
    """Outside of an arm from the rail up, over the roll, and down the inside: (x from the middle of the arm, z, spine point, angle)."""
    out = [(X - ARM_X, z, (0, z)) for z in np.linspace(RAIL, .425, 13)]
    a0 = math.atan2(-.070, X - ARM_X - .004); arc = [a0 + (math.pi + .15 - a0) * i / 110 for i in range(111)]
    out += [(ARM_R * math.cos(a), ARM_R * math.sin(a) + ARM_Z, (0, ARM_Z), a) for a in arc]
    x = ARM_R * math.cos(arc[-1]); out += [(x + .004 * min(1, k), z, (0, z)) for k, z in enumerate(np.linspace(ARM_Z - .02, RAIL, 8))]
    return [(p + (None,))[:4] for p in out]


def frame(side):
    """One arm with its side panel: the front pleated around a welted panel."""
    s, prof = side, arm_profile(); run = [0]
    for a, b in zip(prof, prof[1:]): run.append(run[-1] + math.dist(a[:2], b[:2]))
    PANEL, edge = .57, .020; ys = [ARM_FRONT + edge] + list(np.linspace(ARM_FRONT + .035, BACK - .012, 46)); rows, uvs = [], []
    def pleat(ang, depth):
        if ang is None: return 0
        q = ang * 8.2 + .5 * math.sin(ang * 3.1 + s); return -depth * (1 - abs(math.sin(q))) ** 2.2
    def row(f, uvf): rows.append([f(i, *p) for i, p in enumerate(prof)]); uvs.append([uvf(i, *p) for i, p in enumerate(prof)])
    def side_point(y, inset=0.0, dent=0.0):
        def f(i, x, z, sp, ang):
            d = Vector((x - sp[0], z - sp[1])); L = d.length; k = (L - inset + pleat(ang, dent) + (wobble((x, y, z), .13, .0022, 5 + s) if ang else wobble((x * .1, y, z), .3, .002, 8 + s) * (0 if z < RAIL + .01 else 1))) / L
            return s * (ARM_X + sp[0] + d.x * k), y, sp[1] + d.y * k
        return f
    def front_point(t, y, dent=0.0):
        def f(i, x, z, sp, ang): return s * (ARM_X + sp[0] + (x - sp[0]) * t), y - pleat(ang, dent), sp[1] + (z - sp[1]) * t
        return f
    flat = lambda t: (lambda i, x, z, sp, ang: (s * (sp[0] + (x - sp[0]) * t) + .4, z if not sp else sp[1] + (z - sp[1]) * t))
    # the flat front: middle panel, welt groove, then the gathered ring out to the rounding
    for t, y in ((.0, -.004), (.2, -.0045), (.4, -.004), (.50, -.002), (.545, .003), (PANEL, .006)): row(front_point(t, ARM_FRONT + y), flat(t))
    panel = soft.skin("arm", rows, uvs, CLOTH, flip=s > 0); rows, uvs = [], []
    for t, y, dent in ((PANEL, .006, 0), (.60, .003, .0035), (.65, -.002, .0045), (.71, -.0045, .0045), (.77, -.004, .004)): row(front_point(t, ARM_FRONT + y, dent), lambda i, x, z, sp, ang, t=t: (s * (ARM_FRONT - (.77 - t) * ARM_R), RAIL + run[i]))
    r0 = edge
    for g in (15, 30, 45, 60, 75):
        g = math.radians(g); row(side_point(ARM_FRONT + r0 - r0 * math.cos(g) - .002, r0 - r0 * math.sin(g), .0035 * math.cos(g) + .001), lambda i, x, z, sp, ang, y=ARM_FRONT + r0 * g / 1.571: (s * y, RAIL + run[i]))
    for k, y in enumerate(ys): row(side_point(y, 0, .0018 * max(0, 1 - k / 4)), lambda i, x, z, sp, ang, y=y: (s * y, RAIL + run[i]))
    for g in (30, 60, 90): g = math.radians(g); row(side_point(BACK - .012 + .010 * math.sin(g), .01 * (1 - math.cos(g))), lambda i, x, z, sp, ang, y=BACK - .012 + .01 * g: (s * y, RAIL + run[i]))
    for t in (.5, 0): row(front_point(t, BACK - .004), flat(t))
    o = join("arm", [soft.skin("arm", rows, uvs, CLOTH, flip=s > 0), panel])
    line = [(s * (ARM_X + x * PANEL), ARM_FRONT + .004, sp[1] + (z - sp[1]) * PANEL) for x, z, sp, ang in prof if z > .40]
    w = soft.welt("w", line, [(0, -1, 0)] * len(line), CLOTH, closed=False, radius=.0042)
    return o, w


def rail():
    """The upholstered base: one strip around the front, from one rear corner to the other, turned in at the bottom and the top."""
    r = .014; path = []; ys = list(np.linspace(BACK - .012, FRONT + r, 40))
    path += [(-X, y, -1, 0) for y in ys]
    path += [(-X + r - r * math.cos(a), FRONT + r - r * math.sin(a), -math.cos(a), -math.sin(a)) for a in (math.radians(18 * i) for i in range(1, 6))]
    xs = list(np.linspace(-X + r, X - r, 90))[1:-1]; path += [(x, FRONT, 0, -1) for x in xs]
    path += [(-x, y, -nx, ny) for x, y, nx, ny in reversed(path[:len(ys) + 5])]
    s = [0]
    for a, b in zip(path, path[1:]): s.append(s[-1] + math.dist(a[:2], b[:2]))
    s = [v - s[len(ys) - 1] for v in s]; rows, uvs = [], []
    levels = [(FOOT + .003, .02), (FOOT, .008), (FOOT + .002, .0025), (FOOT + .007, 0)] + [(z, 0) for z in np.linspace(FOOT + .02, RAIL - .007, 12)] + [(RAIL - .002, .003), (RAIL, .010), (RAIL + .001, .022)]
    for z, inset in levels:
        row = []
        for x, y, nx, ny in path:
            i = inset if z < .1 or y < ARM_FRONT + .02 else 0; b = wobble((x, y, z), .3, .003, 2) * min(1, max(0, (RAIL - z) / .05)) * min(1, (z - FOOT) / .03)
            row.append((x + nx * (b - i), y + ny * (b - i), z if y < ARM_FRONT + .02 else min(z, RAIL)))
        rows.append(row); uvs.append([(v, z - inset) for v in s])
    return soft.skin("rail", rows, uvs, CLOTH)


def backrest():
    lo, hi = (-X + .001, .30, FOOT + .002), (X - .001, BACK, .772)
    def warp(p):
        k = max(0, (p.z - .42) / (.772 - .42)); front = (hi[1] - p.y) / (hi[1] - lo[1])
        y = p.y + front * .095 * k if front > 0 else p.y
        dip = .006 * math.sin(math.pi * (p.x + X) / (2 * X)) * max(0, (p.z - .70) / .07)              # the top line sinks a little between the ends
        out = wobble((p.x, 0, p.z), .35, .0035, 6) - .003 * math.sin(math.pi * (p.x + X) / (2 * X)) * math.sin(math.pi * min(1, max(0, (p.z - .07) / .70)))
        return Vector((p.x, y + out * (1 if front < .5 else 0) * min(1, (X - abs(p.x)) / .05), p.z - dip))
    o = soft.block("backrest", lo, hi, .016, CLOTH, step=.045, warp=warp, skip=("-z",)); world_uv(o)
    soft.reduce(o, 1000, hide=lambda c, n: n.y < -.3 and c.z < .42)
    return o


def feet():
    out = []
    for sx in (-1, 1):
        for y in (-.402, .418):
            f = box("foot", (-.040, -.040, 0), (.040, .040, .075), WOOD, bevel=.0025)
            for v in f.data.vertices: k = 1 - .30 * (1 - v.co.z / .075); v.co.x *= k; v.co.y *= k
            world_uv(f, along="x"); f.location = (sx * .982, y, 0); apply_transform(f); out.append(f)
    return out


def build():
    want = lambda n: not ONLY or n in ONLY
    cushions, body, w = [], [], []
    if want("seat"): cushions += seat(-1) + seat(1)
    if want("back"): cushions += back(-1) + back(1)
    if want("frame"):
        for s in (-1, 1): a, b = frame(s); body.append(a); w.append(b)
        body.append(rail()); shell = join("sofa-frame", body); soft.weld(shell, 3e-4); soft.reduce(shell, 4200); join("sofa-frame", [shell, backrest()] + w)
        join("sofa-feet", feet())
    for i, o in enumerate(cushions): o.name = f"cushion-{i}"
    if cushions: join("sofa-cushions", cushions)
