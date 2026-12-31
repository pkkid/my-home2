"""Long charcoal sofa: two wide seat cushions, slab arms with rounded tops, and a thick upholstered back as wide as the whole sofa,
with one seam in the middle and a panel along the top. Every cover is settled as cloth over its filling."""
import math, os
import numpy as np
from bl.common import *
from mathutils import Vector
import cushionkit as soft
from cushionkit import wobble

CLOTH = "fabric-woven-charcoal"
X, FRONT, REAR, LOW = 1.024, -0.464, 0.466, 0.034       # sides, front of the arms, rear, underside
ARM, ARM_TOP, TOP = 0.836, 0.612, 0.856                 # inside of an arm, its height, height of the back
ONLY = os.environ.get("ONLY", "")


def loop(ids, co, nr, ok):
    """The seam points that pass ok, in order, starting after the longest gap."""
    ids = [i for i in ids if ok(co[i])]; k = max(range(len(ids)), key=lambda i: np.linalg.norm(co[ids[i]] - co[ids[i - 1]])); ids = ids[k:] + ids[:k]; return co[ids], nr[ids]


def seat(s):
    ring = [(s * .003, .205, .015), (s * .003, -.457, .022), (s * (ARM - .004), -.457, .035), (s * (ARM - .004), .205, .015)]; ring = ring if s > 0 else ring[::-1]
    ring = soft.outline(ring, .0125, lambda p: (p.x, p.y - (.007 * max(0, math.cos((abs(p.x) - .42) / .42 * math.pi / 2)) if p.y < -.40 else 0))); mid = Vector((s * .42, -.13)); low, top = .284, .428
    def place(x, y, k, d):
        r = Vector(((x - mid.x) / .50, (y - mid.y) / .40)).length
        crown = .024 * (1 - math.exp(-d / .032)) + .017 * max(0, 1 - r * r) ** .8 - .008 * math.exp(-((x - mid.x - .06) ** 2 + (y + .08) ** 2) / .035)
        t = top + wobble((x, y, 0), .28, .006, 3 + s)
        return (x, y, t + crown + wobble((x, y, 1), .17, .004, s)) if k == 0 else (x, y, low) if k == 1 else (x, y, t + (low - t) * k)
    o, up, down, dist = soft.cushion("seat", ring, place, CLOTH, step=.0125, band=8, uv_shift=(.19 * s, .07), bulge=.012)
    co = soft.points(o); m = len(dist); h = np.full(len(co), .15); h[up] = .30; h[m:2 * m] = 1; h[down] = 1; h[2 * m:] = .22; h[co[:, 1] > .15] = 1
    z = np.ones(len(co)); z[up] = 0; z[down] = 0
    soft.settle(o, 40, quality=6, hold=h, hold_strength=6, slack=z, slack_amount=.034, pressure=.35, gravity=.3, tension=25, bend=.12, self_hit=.004); soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o)
    w = [soft.welt("w", *loop(up, co, nr, lambda p: p[1] < .15), CLOTH, closed=False, radius=.0036, spread=150, sides=5), soft.welt("w", *loop(down, co, nr, lambda p: p[1] < -.42), CLOTH, closed=False, radius=.0036, spread=150, sides=5)]
    soft.reduce(o, 4450, hide=lambda c, n: n.z < -.7 and c.z < .30 or c.y > .19 or abs(c.x) > ARM - .02 and c.y > -.42 and c.z < .39); return [o] + w


def back(s):
    H = TOP - LOW; ring = [(s * .001, 0, .006), (s * X, 0, .012), (s * X, H, .040), (s * .001, H, .009)]; ring = ring if s > 0 else ring[::-1]; ring = soft.outline(ring, .0135)
    def front(z): return .150 + max(0, z - .42) * .235                                  # the front leans back
    def place(x, v, k, d):
        a = (abs(x) - .5) / .5; z = LOW + v; b = max(0, (z - .42) / (TOP - .42)); dip = -.010 * math.exp(-((abs(x) - .50) / .33) ** 2) * b ** 3 + wobble((x, 0, 3), .33, .009, 4) * b ** 2
        crown = .016 * (1 - math.exp(-d / .028)) + .034 * max(0, 1 - a * a) ** .7 * math.exp(-((b - .40) / .42) ** 2)
        yf, yr = front(z) - crown + wobble((x, v, 5 + s), .21, .011, s) * min(1, d / .06), REAR + (.004 * (1 - math.exp(-d / .03)) + wobble((x, v, 9), .3, .003, 5))
        if k == 0: return x, yf, z + dip
        if k == 1: return x, yr, z + dip * .6
        y0, y1 = front(z), REAR; return x, y0 + (y1 - y0) * k, z + dip + .012 * math.sin(math.pi * k) * (v > H - .02)
    o, fr, re, dist = soft.cushion("back", ring, place, CLOTH, step=.0135, band=12, uv_shift=(.23 * s + .1, .11), bulge=.004)
    co = soft.points(o); m = len(dist); e = np.array(dist); H_ = np.full(len(co), .16); H_[:m] = .13 + .06 * (e < .03); H_[fr] = .24; H_[re] = .5; H_[m:2 * m] = .8; H_[co[:, 2] < .42] = 1
    z = np.ones(len(co)); z[fr] = 0; z[re] = 0; z[m:2 * m] = .3
    soft.settle(o, 42, quality=6, hold=H_, hold_strength=6, slack=z, slack_amount=.052, pressure=.26, gravity=.8, tension=25, bend=.10, self_hit=.004); soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o)
    w = [soft.welt("w", *loop(fr, co, nr, lambda p: p[2] > .43 and abs(p[0]) > .012 or p[2] > TOP - .03), CLOTH, closed=False, radius=.0034, spread=150, sides=5), soft.welt("w", *loop(re, co, nr, lambda p: p[2] > .05 and abs(p[0]) > .03 or p[2] > TOP - .02), CLOTH, closed=False, radius=.0034, longest=.09, spread=150, sides=5)]
    soft.reduce(o, 2900, hide=lambda c, n: c.z < .42 and (n.y < -.5 or abs(c.x) < .01 and abs(n.x) > .6) or abs(c.x) < ARM and c.z < .40 and c.y < .40 or n.z < -.7 and c.z < LOW + .01); return [o] + w


def arm(s):
    lo = ARM; ring = [(s * lo, LOW, .008), (s * (X + .003), LOW, .012), (s * X, ARM_TOP, .058), (s * lo, ARM_TOP, .050)]; ring = ring if s > 0 else ring[::-1]; ring = soft.outline(ring, .011); deep = .70
    def place(x, z, k, d):
        crown = .005 * (1 - math.exp(-d / .02)) + wobble((x, z, 2), .12, .002, s); y = {0: FRONT - crown, 1: FRONT + deep}.get(k, FRONT + deep * k); f = min(1, max(0, (z - .45) / .16))
        side = wobble((0, y, z), .26, .005, 6 + s) * (0 if z < .06 else 1); return x + side, y, z + (.010 * math.sin(math.pi * min(1, k * 1.1)) * f + .012 * k * f + wobble((x, y, 1), .22, .005, 8 + s) * f if k > 0 else 0)
    o, fr, re, dist = soft.cushion("arm", ring, place, CLOTH, step=.0118, band=48, uv_shift=(.31 * s, .17), bulge=.005); co = soft.points(o); m = len(dist)
    H = np.full(len(co), .20); H[:m] = .30; H[fr] = .55; H[m:2 * m] = 1; H[re] = 1; H[co[:, 2] < .07] = 1; H[(np.abs(co[:, 0]) < ARM + .02) & (co[:, 2] < .44)] = 1; z = np.ones(len(co)); z[fr] = 0; z[re] = 0; z[:m] = .5
    soft.settle(o, 34, quality=6, hold=H, hold_strength=6, slack=z, slack_amount=.026, pressure=.28, gravity=.6, tension=25, bend=.14, self_hit=.004); soft.relax(o, 1); co, nr = soft.points(o), soft.normals(o)
    w = soft.welt("w", *loop(fr, co, nr, lambda p: p[2] > .05), CLOTH, closed=False, radius=.0036, spread=150, sides=5)
    soft.reduce(o, 2200, hide=lambda c, n: c.y > .16 and c.z < .40 and abs(c.x) < X - .03 or abs(c.x) < ARM + .012 and c.z < .40 and c.y > FRONT + .03 or c.y > .20 and n.y > .7 or n.z < -.8 and c.z < .05); return [o, w]


def build():
    parts, want = [], lambda n: not ONLY or n in ONLY
    if want("seat"): parts += [("sofa-cushions", seat(-1) + seat(1))]
    if want("back"): parts += [("sofa-back", back(-1) + back(1))]
    if want("arm"): parts += [("sofa-arms", arm(-1) + arm(1))]
    for n, p in parts: join(n, p)
    if want("frame"):
        r = soft.block("rail", (-ARM - .01, -.444, LOW + .004), (ARM + .01, -.36, .297), .012, CLOTH, step=.10, warp=lambda p: p + Vector((0, wobble((p.x, 0, p.z), .4, .003, 2) - .003 * math.sin(math.pi * (p.z - .03) / .27), 0)), skip=("-z", "+y", "-x", "+x")); world_uv(r); r.name = "sofa-rail"
        f = []
        for x in (-.94, .94):
            for y in (-.40, .40): f.append(box("foot", (x - .035, y - .035, 0), (x + .035, y + .035, LOW + .01), "plastic-black-matte", bevel=.003))
        join("sofa-feet", f)
