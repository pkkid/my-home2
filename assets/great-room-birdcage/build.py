"""Decorative bird cage of cream wire: square, with scrolls at the corners, a flared roof, and an onion on top."""
from shapes import *
M = "paint-furniture-cream"


def build():
    p = []; h, H = .140, .375; sq = lambda a, z: [(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)]
    for z, a, r in ((.010, h + .004, .0050), (.105, h, .0024), (.245, h, .0024), (H, h + .004, .0050), (H + .026, h + .040, .0052)): p.append(rod("ring", sq(a, z), r, M, 6, closed=True))
    p.append(box("floor", (-h, -h, .004), (h, h, .009), M, .001))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(rod("post", [(sx * h, sy * h, 0), (sx * h, sy * h, H + .004)], .0055, M, 8)); d = Vector((sx, sy, 0)).normalized(); c = Vector((sx * h, sy * h, H)); line = [c + d * (.012 + .030 * t * math.cos(a) * 1.0 + .020) + Vector((0, 0, -.022 + .030 * t * math.sin(a))) for t, a in ((1 - .75 * i / 14, 2.6 - .42 * i) for i in range(15))]; p.append(rod("scroll", line, .0026, M, 5))
            p.append(rod("eave", [c + Vector((0, 0, .004)), c + d * .030 + Vector((0, 0, .006)), c + d * .056 + Vector((0, 0, .026)), c + d * .072 + Vector((0, 0, .044))], [.004, .004, .0036, .002], M, 6)); p.append(rod("hip", bend([Vector((sx * (h + .040), sy * (h + .040), H + .026)), Vector((sx * .105, sy * .105, H + .040)), Vector((sx * .062, sy * .062, H + .062))], 4), .0036, M, 6))
    for i in range(1, 9):
        t = -h + 2 * h * i / 9
        for q in (((t, -h), 0), ((t, h), 0), ((-h, t), 0), ((h, t), 0)): p.append(rod("wire", [(*q[0], .010), (*q[0], H)], .0016, M, 4))
        for s in (-1, 1):
            u = t / h; p.append(rod("roof", [(t * 1.28, s * (h + .040), H + .026), (t * .8, s * .105, H + .040), (t * .44, s * .062, H + .062)], .0014, M, 4)); p.append(rod("roof", [(s * (h + .040), t * 1.28, H + .026), (s * .105, t * .8, H + .040), (s * .062, t * .44, H + .062)], .0014, M, 4))
    z0 = H + .062; circle = lambda r, z, n=20: [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)]; p += [rod("ring", sq(.062, z0), .0034, M, 5, closed=True), rod("ring", circle(.090, z0 + .060), .0020, M, 5, closed=True), rod("ring", circle(.016, z0 + .160), .0026, M, 5, closed=True)]
    for k in range(12): a = 2 * math.pi * k / 12; p.append(rod("onion", [(r * math.cos(a), r * math.sin(a), z0 + z) for r, z in smooth_line([(.058, 0), (.080, .025), (.091, .056), (.078, .094), (.042, .126), (.018, .152), (.010, .176)], 12)], .0018, M, 5))
    f = turned("tip", [(.010, z0 + .172), (.013, z0 + .176), (.007, z0 + .182), (.011, z0 + .190), (.005, z0 + .199), (0, z0 + .208)], M, 14); p.append(f); fuse("cage", p)
