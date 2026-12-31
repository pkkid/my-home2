"""Double vanity: warm brown maple, a pair of framed doors on both sides, three drawers between them, bow handles of brushed nickel. Open on top, the counter closes it. Back at y=+.2725."""
from bl.common import *
from bathkit import *
P = "wood-maple-cinnamon"; W, H, KICK, D = 1.535, .84, .10, .545; F = -D / 2 + .019; N = "metal-nickel-brushed"; k = 0


def b(lo, hi, along="z", e=.001):
    global k; k += 1; o = box("part", lo, hi, P, bevel=e); grain(o, along, k); return o


def front(x0, x1, z0, z1, door=True):
    """A flat panel in a mitred frame, or a slab with a small step."""
    global k; k += 1; R = [(0, 0, .0015), (0, .0165, .0015), (.0020, .0190, .002)]
    if door: R += [(.052, .0190, .001), (.0555, .0150, .001), (.0580, .0105, .001)]
    o = panel("front", x1 - x0, z1 - z0, R, P, at=((x0 + x1) / 2, F, (z0 + z1) / 2)); grain(o, "z" if door else "x", k); return o


def pull(x, z, up):
    h = .048; q = [(-h, 0), (-h, .012), (-h * .82, .022), (-h * .4, .027), (0, .0285), (h * .4, .027), (h * .82, .022), (h, .012), (h, 0)]; y = F - .0188
    pts = [(x, y - d, z + s) if up else (x + s, y - d, z) for s, d in q]; return [rod("pull", pts, [.0055, .0045, .0040, .0044, .0050, .0044, .0040, .0045, .0055], N, 10)] + [turned("foot", [(.0085, 0), (.0080, .002), (.0055, .004)], N, 16, at=(p[0], y, p[2]), toward=(0, -1, 0)) for p in (pts[0], pts[-1])]


def build():
    X = W / 2; m = .20; B = []; T = []
    for s in (-1, 1): B.append(b((s * X, F, KICK), (s * (X - .018), D / 2, H))); B.append(b((s * X, F + .070, 0), (s * (X - .018), D / 2, KICK + .001)))
    for x0, x1 in ((-X + .0175, -X + .040), (-m - .022, -m + .018), (m - .018, m + .022), (X - .040, X - .0175)): B.append(b((x0, F, KICK), (x1, F + .019, H)))
    for z0, z1 in ((KICK, KICK + .030), (H - .045, H)): B.append(b((-X + .017, F + .0004, z0), (X - .017, F + .019, z1), "x"))
    B += [b((-X + .017, F + .012, KICK + .02), (X - .017, F + .0185, H - .02), "x"), b((-X + .010, F + .072, 0), (X - .010, F + .088, KICK + .001), "x"), b((-X + .001, F + .002, KICK), (X - .001, D / 2, KICK + .012), "x")]
    for s in (-1, 1):
        a, e = m + .012, X - .014; c = (a + e) / 2; B.append(front(*sorted((s * a, s * e)), .690, .818, False))
        for x0, x1, q in ((a, c - .0015, c - .030), (c + .0015, e, c + .030)): B.append(front(*sorted((s * x0, s * x1)), .112, .680)); T += pull(s * q, .565, True)
    for z0, z1 in ((.690, .818), (.408, .680), (.112, .398)): B.append(front(-m + .008, m - .008, z0, z1, z1 < .7)); T += pull(0, (z0 + z1) / 2, False)
    fuse("cabinet", B); fuse("pulls", T, "dynamic")
