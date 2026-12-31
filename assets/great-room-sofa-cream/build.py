"""Deep cream sofa: low padded arms and back, two plump seat cushions, two thick back cushions with seams, and a small pillow at each end."""
import loungekit as lk
import cushionkit as soft
from bl.common import *
F, D = "fabric-suede-cream", "wood-espresso"


def build():
    body = [lk.pad("rail", (-.95, -.47, .045), (.95, .30, .270), .03, F, 800, puff=.006, skip=("-z", "+y")), lk.pad("rear", (-1.05, .315, .045), (1.05, .500, .690), .055, F, 1400, puff=.010, step=.05, soft_=.006)]
    for s in (-1, 1): body.append(lk.pad("arm", (min(s * .895, s * 1.06), -.485, .045), (max(s * .895, s * 1.06), .47, .600), .055, F, 1300, puff=.012, step=.04, soft_=.006, seed=4 + s))
    for i, o in enumerate(body): o.name = f"b-{i}"
    join("sofa-frame", body)
    for x in (-.95, .95):
        for y in (-.40, .42): box("foot", (x - .035, y - .035, 0), (x + .035, y + .035, .06), D, bevel=.003, role="dynamic")
    c = []
    for s in (-1, 1): c += lk.seat(min(s * .002, s * .892), max(s * .002, s * .892), -.505, .30, .262, .472, F, 3000, crown=.05, seed=s + 3, slack=.05, wrinkle=.012, hidden=.12)
    for s in (-1, 1): c += lk.back(s * .445, .448, .440, .170, (.175, .455), 13, F, 3300, seed=s + 6, puff=.055, slack=.065, welt=.004, wall=.33, sag=.012)
    for i, o in enumerate(c): o.name = f"c-{i}"
    join("sofa-cushions", c)
