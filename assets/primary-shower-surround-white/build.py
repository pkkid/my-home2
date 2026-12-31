"""White acrylic shower: a curb in front, a floor that falls to a round drain, three smooth walls, and in both corners a raised part with a shelf on top and a low seat. A chrome rail runs between them.
z=0 is the bathroom floor, the opening faces -y."""
from bl.common import *
from bathkit import *
M, W, D, TOP, CURB, T = "acrylic-white", 1.606, .725, 1.93, .10, .085; C = "metal-chrome-polished"; DR = (0, .05); FRONT = -D / 2; FL = .040


def build():
    n = 7; y0, y1 = FRONT + T, D / 2; cy, h = (y0 + y1) / 2, y1 - y0; R = [(rrect(W - .004, h - .002, .012, n, 0, cy), CURB)]
    for i, z, r in ((.012, FL + .022, .030), (.018, FL + .011, .036), (.032, FL + .006, .050), (.056, FL + .004, .066)): R.append((rrect(W - 2 * i, h - 2 * i, r, n, 0, cy), z))
    R = around(R, DR); R += drained(*R[-1], DR, .052, FL - .010, .130); pan = loft("pan", [lay(p, z) for p, z in R], M, angle=50)
    if sum(p.normal.z * p.area for p in pan.data.polygons if p.center.z < .05) < 0: pan.data.flip_normals()
    x, b = W / 2, D / 2; Bx = lambda lo, hi, e=.012: box("part", lo, hi, M, bevel=e); P = [pan, Bx((-x, FRONT, 0), (x, FRONT + T, CURB), .012)]
    P += [box("back", (-x, b - .010, FL), (x, b, TOP), M, .003)] + [box("side", (s * x, FRONT, CURB - .02), (s * (x - .010), b, TOP), M, .003) for s in (-1, 1)]
    for s in (-1, 1):
        w = .36 if s < 0 else .42; a = lambda u: s * (x - u)
        P += [Bx((a(w), b - .105, FL - .01), (a(.004), b - .004, 1.12), .016), Bx((a(.075), FRONT + .12, FL - .01), (a(.004), b - .004, 1.12), .016), Bx((a(w - .030), b - .350, FL - .01), (a(.02), b - .06, .47), .024)]
        P.append(box("flange", (s * x, FRONT, CURB - .02), (s * (x - .030), FRONT + .020, TOP), M, .004))
    fuse("surround", P, "shell"); rail = [rod("rail", [(-x + .358, b - .055, .98), (0, b - .055, .98), (x - .418, b - .055, .98)], .0095, C, 16)] + [turned("cap", [(.020, 0), (.019, .004), (.012, .007)], C, 24, at=(q, b - .055, .98), toward=(s, 0, 0)) for q, s in ((-x + .3598, 1), (x - .4198, -1))]
    at = (*DR, FL - .009); rim = turned("rim", [(.0400, .0010), (.0415, .0022), (.0470, .0026), (.0520, .0014), (.0545, -.0004), (.0540, -.0020)], C, 48, at=at); bars = [turned("ring", [(r - .0017, .0006), (r + .0012, .0014), (r + .0017, .0006), (r - .0012, -.001), (r - .0017, .0006)], C, 36, at=at) for r in (.0085, .0165, .0245, .0325)]
    spokes = [place(box("spoke", (-.041, -.0016, -.0012), (.041, .0016, .0011), C, bevel=0), at, turn=45 * i) for i in range(4)]; well = turned("well", [(.0415, .0012), (.0400, -.004), (.0380, -.028), (0, -.029)], "rubber-black", 36, at=at); well.data.flip_normals(); fuse("metal", rail + [rim, well] + bars + [o for o in spokes if o], "dynamic")
