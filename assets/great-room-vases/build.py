"""Two tall dark vases of upright slats, wide at the shoulder and narrow at the foot. The taller one holds dry twigs."""
from shapes import *
W = "wood-espresso"


def vase(cx, cy, H, R, seed):
    out = []; n = 10; r = lambda t: R * (.62 + .38 * math.sin(math.pi * min(1, t * .78 + .02)) ** 1.0 - .10 * max(0, t - .8) / .2)
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; g = .035
        rings = [[(math.cos(q) * r(t) * s, math.sin(q) * r(t) * s, H * t) for q, s in ((a + g, 1), (b - g, 1), (b - g, .90), (a + g, .90))] for t in (i / 9 for i in range(10))]; o = loft("slat", rings, W, seed=seed + k, angle=40); out.append(o)
    out.append(turned("core", [(0, .002)] + [(r(i / 9) * .925, max(.002, H * i / 9 - (.010 if i == 9 else 0))) for i in range(10)] + [(r(1) * .86, H - .010), (r(.93) * .84, H - .06), (0, H - .06)], "wood-ebony", segments=30))
    for o in out: o.data.transform(Matrix.Translation((cx, cy, 0)))
    return out


def build():
    fuse("vases", vase(.125, .01, .70, .105, 1) + vase(-.125, -.01, .50, .090, 21)); r = random.Random(5); t = []
    for k in range(11):
        a = 2 * math.pi * k / 11 + r.uniform(-.3, .3); l = r.uniform(.26, .36); q = r.uniform(.02, .06); p = [Vector((.125 + math.cos(a) * .03, .01 + math.sin(a) * .03, .645))]
        for i in range(1, 7): p.append(p[-1] + Vector((math.cos(a) * q / 6 * i / 2.5 + r.uniform(-.007, .007), math.sin(a) * q / 6 * i / 2.5 + r.uniform(-.007, .007), (l + .05) / 6)))
        t.append(rod("twig", p, [.0030 - .0003 * i for i in range(7)], "wood-brown-umber", 5)); s = p[3]; t.append(rod("twig", [s, s + Vector((r.uniform(-.03, .03), r.uniform(-.03, .03), .05)), s + Vector((r.uniform(-.05, .05), r.uniform(-.05, .05), .11))], [.0016, .0013, .0008], "wood-brown-umber", 4))
    fuse("twigs", t)
