"""The deck set of dark brown plastic lumber: one chair or bench of any width. Every board has its own grain, rounded edges, and real screws."""
import sys
from bl.common import *
from porchkit import *

LUMBER, T = "poly-lumber-brown", 0.032


def seat(width, middle=False):
    """Front faces -Y. width: outside of the arms."""
    a = width / 2; xs = a - 0.077; parts = []; k = 0                                 # xs: outside of the uprights
    def next_():
        nonlocal k; k += 1; return k + round(width * 10)
    lean = Vector((0, 0.150, 0.498)).normalized(); foot = (0.165, 0.352); face = Vector((0, -lean.z, lean.y))
    P = lambda t, d: Vector((0, foot[0], foot[1])) + lean * t + face * -d           # t up the back, d behind its front edge
    for s in (-1, 1):
        # upright of the back and rear leg from one bent board
        q = [P(0.520, 0.0), P(0.0, 0.0), Vector((0, 0.191, 0.0)), Vector((0, 0.243, 0.0)), Vector((0, 0.2555, 0.300)), P(0.0, 0.078), P(0.520, 0.0625)]; q = [(p.y, p.z) for p in q]
        x0, x1 = sorted((s * (xs - T), s * xs)); up = slab("upright", q, x0, x1, LUMBER, (0, 0.18, 1), next_(), bevel=0.005); parts.append(up)
        # rail along the seat, falls a little to the back
        r = [(-0.352, 0.292), (-0.346, 0.286), (0.1835, 0.262), (0.173, 0.344), (-0.340, 0.386), (-0.352, 0.376)]; parts.append(slab("rail", r, x0, x1, LUMBER, (0, 1, -0.05), next_(), bevel=0.005))
        # front leg outside the rail, leaning, narrower at the foot
        y0, y1 = sorted((s * (xs + 0.0003), s * (xs + T))); f = [(-0.322, 0.0), (-0.266, 0.0), (-0.190, 0.340), (-0.176, 0.5885), (-0.262, 0.5885), (-0.278, 0.340)]; parts.append(slab("leg", f, y0, y1, LUMBER, (0, 0.2, 1), next_(), bevel=0.005))
        # arm: a flat board, notched where it passes the back
        i, o = s * (a - 0.106), s * a; n = s * (xs + 0.0006); top = P(0.262, 0.0); yb, ye = top.y - 0.004, top.y + 0.092
        plan = [(i, -0.368), (i + s * 0.007, -0.375), (o - s * 0.007, -0.375), (o, -0.368), (o, ye - 0.006), (o - s * 0.006, ye), (n, ye), (n, yb), (i, yb)]
        plan = plan if s > 0 else plan[::-1]; arm = extrude("arm", plan, 0.028, LUMBER, axis="z", at=0.589, bevel=0.006, segments=3); parts.append(lay(arm, (0, 1, 0), next_()))
        for y, z in ((-0.232, 0.352), (-0.246, 0.300)): parts += bolt((s * (xs + T - 0.0002), y, z), (s, 0, 0))
        for t in (0.028, -0.030): p = P(max(t, 0), 0.040); parts += bolt((s * (xs - 0.0002), 0.205 if t < 0 else p.y, p.z + min(t, 0) * 1.0), (s, 0, 0))
        p = P(0.470, 0.036); parts += bolt((s * (xs - 0.0002), p.y, p.z), (s, 0, 0))
    inner = xs - T - 0.0004
    for i, t in enumerate((0.062, 0.196, 0.330, 0.464)):                             # four back slats, a little behind the front edge of the uprights
        lo, hi = t - 0.044, t + 0.044; q = [P(lo, 0.006), P(hi, 0.006), P(hi, 0.028), P(lo, 0.028)]; parts.append(slab("slat", [(p.y, p.z) for p in q], -inner, inner, LUMBER, (1, 0, 0), next_(), bevel=0.004))
        if middle: p = P(t, 0.0062); parts += bolt((0, p.y, p.z), tuple(face), r=0.0045)
    fall = lambda y: 0.372 - 0.0785 * (y + 0.34)                                      # top of the seat slats
    for i in range(8):
        y = -0.330 + 0.0682 * i; z = fall(y); h = 0.058 if i == 0 else 0.026; parts.append(plank("seat-slat", (-inner, y - 0.018, z - h), (inner, y + 0.018, z), LUMBER, (1, 0, 0), next_(), bevel=0.007 if i == 0 else 0.005))
    parts.append(plank("tie", (-inner, 0.158, 0.268), (inner, 0.180, 0.328), LUMBER, (1, 0, 0), next_()))
    if middle:
        m = [P(0.500, 0.0282), P(0.0, 0.0282), Vector((0, 0.195, 0.262)), Vector((0, 0.241, 0.262)), P(0.0, 0.078), P(0.500, 0.0625)]; parts.append(slab("post", [(p.y, p.z) for p in m], -T / 2, T / 2, LUMBER, (0, 0.18, 1), next_()))
        b = [(-0.300, 0.300), (0.1945, 0.264), (0.185, fall(0.185) - 0.004), (-0.3105, fall(-0.3105) - 0.004)]; parts.append(slab("beam", b, -T / 2, T / 2, LUMBER, (0, 1, -0.05), next_()))
        f = [(-0.302, 0.0), (-0.252, 0.0), (-0.206, 0.294), (-0.284, 0.300)]; parts.append(slab("middle-leg", f, -T / 2, T / 2, LUMBER, (0, 0.2, 1), next_()))
    return fuse("settee" if middle else "chair", parts)
