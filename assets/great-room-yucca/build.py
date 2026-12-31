"""Tall cane yucca in a brown pot: two bare tan canes of different height with a small tuft, and one with a full head of stiff leaves."""
from bl.common import *
from potted import *


def build():
    pot("terracotta-brown", .125, .165, .27, lip=(.035, .008), wall=.010, belly=.006, segments=48); soil(.240, .150, 4); B, C = Green(), Green()
    for k, (foot, top, r0, n, L) in enumerate((((.02, .03), (.010, .072, 1.38), .030, 54, .43), ((-.07, .02), (-.115, .03, 1.05), .027, 0, 0), ((.05, -.05), (.080, -.115, .78), .026, 0, 0))):
        a = Vector((*foot, .225)); b = Vector(top); P = [Vector(p) for p in smooth_line([a, a.lerp(b, .35) + Vector((.012, .006, 0)), a.lerp(b, .7) + Vector((-.008, .004, 0)), b], 18)]; q = len(C.V); C.stalk(P, r0, r0 * .82, 14, line=True); d = (P[-1] - P[-3]).normalized(); r = random.Random(3 + k)
        for i in range(n):
            t = i / (n - 1); w = i * GOLD + r.uniform(-.2, .2); o = Vector((math.cos(w), math.sin(w), 0)); el = -.15 + 1.50 * t; at = b - d * (.16 * (1 - t)) + o * .018 * (1 - .6 * t); f = o * math.cos(el) + d * math.sin(el); l = L * r.uniform(.88, 1.06) * (.80 + .5 * t - .38 * t * t); l = l if f.y < .5 else l * .72; B.leaf(at, f, d * math.cos(el) - o * math.sin(el), l, .040 * r.uniform(.88, 1.1), STRAP, r.randrange(999), nx=1, ny=8, fold=.30, droop=1.05 - .85 * t + r.uniform(-.15, .15), twist=r.uniform(-.25, .25), thick=.0008, follow=True)
    for v in B.V: v.x = v.x if v.x < .24 else .24 + (v.x - .24) * .25; v.y = v.y if v.y > -.22 else -.22 + (v.y + .22) * .25      # it stands in a corner: leaves bend along the walls
    B.done("leaves", "leaf-yucca-green"); C.done("canes", "cane-yucca-tan")
    P = [v.co for o in bpy.data.objects for v in o.data.vertices]; m = [(max(p[i] for p in P) + min(p[i] for p in P)) / 2 for i in (0, 1)]; print("SHIFT size", m)
    for o in bpy.data.objects: o.data.transform(Matrix.Translation((-m[0], -m[1], 0)))
