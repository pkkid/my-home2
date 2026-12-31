"""Oval coffee table: a warm walnut top with a knife edge, glued up from strips, on four splayed tapered legs with a cross frame."""
from shapes import *
W = "wood-walnut-mahogany"


def build():
    n = 96; ring = [(.55 * math.copysign(abs(math.cos(a)) ** .94, math.cos(a)), .375 * math.copysign(abs(math.sin(a)) ** .94, math.sin(a))) for a in (2 * math.pi * k / n for k in range(n))]; slab("top", ring, .394, .420, W, edge=.004, strips=[-.26, -.15, -.05, .06, .16, .27], seed=4, under=.022); p = []
    for x in (-1, 1):
        for y in (-1, 1): a, b = Vector((x * .30, y * .17, .394)), Vector((x * .43, y * .27, 0)); p.append(ground(bar("leg", [a, a.lerp(b, .5), b], [.052, .042, .026], [.034, .030, .022], W, across=(1, 0, 0), r=.008, seed=x * 3 + y + 7, ease=0)))
    for y in (-.17, .17): p.append(board("rail", (-.31, y - .012, .350), (.31, y + .012, .394), W, "x", .003, 5))
    for x in (-.30, .30): p.append(board("rail", (x - .012, -.17, .350), (x + .012, .17, .394), W, "y", .003, 6))
    fuse("legs", p)
