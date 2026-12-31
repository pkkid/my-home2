"""Wall piece: a black metal frame with three flat birch slices for trunks, black metal branches, and two small birds. Wall at y=0, origin in the middle."""
from shapes import *


def build():
    B = "metal-black-powder"; hw, hh, t = .22, .30, .0125; m = [box("f", a, b, B, .001) for a, b in (((-hw, -.022, -hh), (-hw + t, -.002, hh)), ((hw - t, -.022, -hh), (hw, -.002, hh)), ((-hw, -.022, -hh), (hw, -.002, -hh + t)), ((-hw, -.022, hh - t), (hw, -.002, hh)))]; w = []; r = random.Random(4)
    for k, (x, lean, a, top) in enumerate(((-.085, .012, .031, .262), (.022, -.004, .027, .272), (.115, .010, .025, .270))):
        L, R = [], []
        for i in range(13): q = i / 12; z = -.287 + (top + .287) * q; c = x + lean * q + .004 * math.sin(q * 5 + k); g = a * (1 - .38 * q) + r.uniform(-.0022, .0022); L.append((c - g, z)); R.append((c + g + r.uniform(-.002, .002), z))
        o = extrude("trunk", R + L[::-1], .012, "wood-tan-natural", "y", -.034, .0015); grain(o, "z", k + 2); w.append(o)
    fuse("trunks", w); y = -.018
    for pts in ([(-.205, -.04), (-.150, .04), (-.130, .13), (-.165, .22), (-.150, .288)], [(-.150, .04), (-.120, -.06), (-.150, -.18), (-.140, -.288)], [(-.050, -.288), (-.030, -.15), (-.050, -.02), (-.020, .10), (-.040, .20), (-.015, .288)], [(-.045, .0), (.010, .06), (.060, .09), (.070, .19), (.055, .288)], [(.062, .09), (.075, -.02), (.060, -.13), (.080, -.288)], [(.070, .0), (.130, .05), (.170, .12), (.165, .21), (.206, .26)], [(.168, .12), (.206, .06)], [(.072, -.06), (.135, -.12), (.165, -.20), (.206, -.23)], [(-.140, .17), (-.090, .20), (-.050, .19)]): q = bend([(a, y, b) for a, b in pts], 4); m.append(rod("branch", q, [.0042 - .0016 * i / len(q) for i in range(len(q))], B, 6))
    bird = [(-.052, .006), (-.040, .017), (-.026, .020), (-.012, .012), (.012, .010), (.036, .000), (.064, -.010), (.060, -.016), (.030, -.014), (.012, -.022), (-.012, -.022), (-.030, -.008), (-.042, .003)]
    for cx, cz, s, k, mat in ((-.150, .150, 1.0, 1.05, "metal-bronze-copper"), (.090, .062, -1, .95, B)): m.append(extrude("bird", [(cx + s * k * a, cz + k * b) for a, b in (bird if s > 0 else bird[::-1])], .003, mat, "y", -.044, .0008)); m.append(rod("pin", [(cx, -.018, cz - .01), (cx, -.042, cz - .01)], .002, B, 5))
    fuse("metal", m)
