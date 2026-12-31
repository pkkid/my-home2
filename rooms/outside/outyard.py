"""The ground between house and woods, from the outlines that pipeline/blockout.py smooths: beds with a cut edge and a soft mound."""
import math
import numpy as np
from bl.house import ROOT, faces, mesh_of

YARD = np.load(ROOT / "build/blockout/yard.npz")


def build(coarse):
    beyond(); below()
    coarse(mesh_of("ground-mulch", YARD["mulch"], "soil-mulch", atlas="outside"), 0.5); mesh_of("lawn-edge", YARD["edge"], "soil-potting", atlas="outside")


def beyond(edge=(-30, 30, 46), wide=48):
    """More ground past the back edge of the measured land, under the far trees. The sides and the front belong to assets/street-lawns."""
    t = np.concatenate([faces("woods", "outside"), faces("woods", "")]); t = t[(t[..., 1] > edge[2] - 0.02).sum(1) == 2]; z = float(t[t[..., 1] > edge[2] - 0.02][:, 2].mean()); out = []
    for q in t:
        a, b = sorted(q[q[:, 1] > edge[2] - 0.02].tolist()); c, d = [b[0], edge[2] + wide, z], [a[0], edge[2] + wide, z]; out += [[a, c, b], [a, d, c]]
    for x0, x1 in ((edge[0] - wide, edge[0]), (edge[1], edge[1] + wide)): a, b, c, d = [x0, edge[2] - 6, z], [x1, edge[2] - 6, z], [x1, edge[2] + wide, z], [x0, edge[2] + wide, z]; out += [[a, b, c], [a, c, d]]
    out = np.array(out, np.float32); up = np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0])[:, 2] > 0; out[~up] = out[~up][:, ::-1]; mesh_of("beyond-woods", out, "soil-mulch", role="dynamic")


def below(x0=-17, y0=-13, x1=15, y1=30, step=1.0, deep=0.12):
    """Dark soil a little under everything. Without it the sky shows through where the ground ends, such as under the shed and along the foundation."""
    from outground import Ground
    G = Ground("lawn", "mulch", "asphalt", "woods"); xs, ys = np.union1d(np.arange(x0, x1 + 0.01, step), (-5.5, 0.8)), np.union1d(np.arange(y0, y1 + 0.01, step), (5.15, 10.88)); z = np.array([[G(x, y) for x in xs] for y in ys]); low = z.copy()
    for d in (1, -1):
        for axis in (0, 1): low = np.minimum(low, np.roll(z, d, axis))
    low -= deep; at = lambda i, j: [xs[i], ys[j], low[j, i]]; out = []
    cellar = lambda i, j: -5.5 <= xs[i] < 0.8 and 5.15 <= ys[j] < 10.88      # not through the basement
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            if cellar(i, j): continue
            a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1); out += [[a, b, c], [a, c, d]]
    X0, X1, Y0, Y1, deep = -5.5, 0.8, 5.15, 10.88, -1.95; edge = sorted({(x, y) for x in xs if X0 <= x <= X1 for y in (Y0, Y1)} | {(x, y) for y in ys if Y0 <= y <= Y1 for x in (X0, X1)}, key=lambda p: math.atan2(p[1] - 8, p[0] + 2.3))      # a pit around it, or the sky would light the gaps in its walls from below
    top = lambda p: float(low[np.searchsorted(ys, p[1]), np.searchsorted(xs, p[0])])
    for a, b in zip(edge, edge[1:] + edge[:1]): out += [[[*a, deep], [*a, top(a)], [*b, top(b)]], [[*a, deep], [*b, top(b)], [*b, deep]]]
    out += [[[X0, Y0, deep], [X1, Y0, deep], [X1, Y1, deep]], [[X0, Y0, deep], [X1, Y1, deep], [X0, Y1, deep]]]
    mesh_of("ground-below", np.array(out, np.float32), "soil-mulch", role="dynamic")
