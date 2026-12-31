"""Cream leather sofa: three seat cushions, three puffy loose back cushions, rolled arms with pleated scroll fronts, and a dark recessed plinth."""
import loungekit as lk
import cushionkit as soft
from bl.common import *
L, D = "leather-cream-warm", "wood-espresso"


def build():
    body = []
    for s in (-1, 1): body += lk.rolled_arm(s, 1.015, .118, .500, 1.120, .070, -.440, .455, L)
    body.append(lk.pad("rail", (-.93, -.432, .070), (.93, -.30, .300), .018, L, 700, puff=.004, skip=("-z", "+y"))); body.append(lk.pad("rear", (-.97, .30, .070), (.97, .470, .740), .03, L, 1000, puff=.004, step=.05))
    o = join("sofa-frame", body); soft.weld(o, 3e-4); soft.reduce(o, 7500)
    box("plinth", (-1.09, -.405, 0), (1.09, .44, .085), D, bevel=.003)
    c = []
    for k in (-1, 0, 1): c += lk.seat(k * .601 - .299, k * .601 + .299, -.462, .28, .285, .462, L, 2500, crown=.034, seed=k + 2, slack=.034, wrinkle=.006)
    for k, a in ((-1, 3), (0, -1), (1, -3)): c += lk.back(k * .600, .308, .440, .150, (.165, .450), 16, L, 2900, seed=k + 5, puff=.085, slack=.085, turn=0, wall=.36, sag=.020)
    for i, o in enumerate(c): o.name = f"c-{i}"
    join("sofa-cushions", c)
