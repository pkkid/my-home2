"""Dark console with four reeded drawer fronts over open shelves in the middle and a cabinet with ribbed glass at each side."""
from shapes import *
import drawer
W, N, G = "wood-espresso", "metal-nickel-brushed", "display-black-glass"; HW, D, H = .76, .225, .90


def moving(name, parts, pivot):
    o = fuse(name, parts); o["role"] = "dynamic"; o.data.transform(Matrix.Translation(-Vector(pivot))); o.location = pivot; return o


def build():
    p = [board("top", (-HW - .012, -D, H - .034), (HW + .012, D, H), W, "x", .004, 1), board("under", (-HW, -D + .012, .690), (HW, D - .004, .706), W, "x", .001, 2)]; c = .315
    for k, x in enumerate((-HW, -c - .012, c - .012, HW - .024)): p.append(board("side", (x, -D + .010, 0), (x + .024, D - .004, H - .033), W, "z", .002, 3 + k))
    for k, x in enumerate((-HW, HW - .045)): p.append(board("foot", (x, -D + .006, 0), (x + .045, -D + .046, .700), W, "z", .003, 8 + k))
    p += [board("shelf", (-HW + .02, -D + .02, z), (HW - .02, D - .006, z + .022), W, "x", .002, 11 + i) for i, z in enumerate((.075, .470))] + [board("back", (-HW + .01, D - .012, .07), (HW - .01, D - .004, H - .03), W, "x", 0, 15), board("kick", (-HW + .02, -D + .03, .035), (HW - .02, -D + .045, .076), W, "x", .001, 14)]
    xs = [-HW + .030, -c + .003, .0, c - .003, HW - .030]; z0, z1 = .718, .858
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        keep, p = p, []; a, b = a + .005, b - .005; p.append(board("front", (a, -D - .002, z0), (b, -D + .016, z1), W, "x", .002, 20 + i)); n = round((b - a - .05) / .022)
        for k in range(n):
            x = a + .025 + (k + .5) * (b - a - .05) / n; r = .0088; sec = [(x + r * math.cos(t), -D - .0015 - r * .62 * math.sin(t)) for t in (math.pi * j / 6 for j in range(7))]; p.append(loft("reed", [[(u, v, z) for u, v in sec] for z in (z0 + .020, z1 - .020)], W, seed=30 + k))
        m = (a + b) / 2; p.append(tube("pull", [Vector(q) for q in [(m - .032, -D - .006, (z0 + z1) / 2), (m - .022, -D - .026, (z0 + z1) / 2 - .003), (m, -D - .031, (z0 + z1) / 2 - .005), (m + .022, -D - .026, (z0 + z1) / 2 - .003), (m + .032, -D - .006, (z0 + z1) / 2)]], [.0045, .006, .0075, .006, .0045], N, segments=10, role="shell")); tray = drawer.tray(b - a - .034, .36, .105, 0, 0, "wood-maple"); inside = drawer.things((0, .20, .0095)) if i == 1 else []
        for o in tray + inside: o.data.transform(Matrix.Translation((m, -D + .0155, z0 + .004)))
        moving(f"drawer-{i + 1}", p + tray + inside, (m, -D, (z0 + z1) / 2)); p = keep
    for s in (-1, 1):                                       # doors with ribbed glass under the outer shelves
        keep, p = p, []; a, b = sorted((s * (HW - .048), s * (c + .014))); y0, y1 = -D + .008, -D + .026
        for lo, hi, al in (((a, y0, .100), (a + .042, y1, .466), "z"), ((b - .042, y0, .100), (b, y1, .466), "z"), ((a + .042, y0, .100), (b - .042, y1, .142), "x"), ((a + .042, y0, .424), (b - .042, y1, .466), "x")): p.append(board("door", lo, hi, W, al, .002, 40 + s))
        o = box("glass", (a + .04, y0 + .008, .14), (b - .04, y0 + .012, .426), "glass-clear", 0, role="dynamic"); world_uv(o); o.data.materials.clear(); o.data.materials.append(material(G)); p.append(o)
        n = round((b - a - .084) / .012); p += [rod("rib", [(a + .042 + (k + .5) * (b - a - .084) / n, y0 + .008, .142), (a + .042 + (k + .5) * (b - a - .084) / n, y0 + .008, .424)], .0055, G, 6, role="dynamic", caps=False) for k in range(n)]; k = turned("knob", [(.004, 0), (.004, .010), (.010, .014), (.011, .020), (.007, .025), (0, .026)], N, 14); p.append(place(k, ((a + .021) if s > 0 else (b - .021), y0, .30), (0, -1, 0))); moving("door-left" if s < 0 else "door-right", p, (s * (HW - .048), y1, .28)); p = keep
    fuse("console", p)
