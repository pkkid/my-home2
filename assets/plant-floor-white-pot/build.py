"""Young Strelitzia nicolai: long grooved leaf stalks that sheathe each other at the foot and large paddle-shaped leaves, in a white pot with flutes."""
from bl.common import *
from potted import *


def build():
    saucer("ceramic-white", 0.105, 0.018, role="shell"); pot("ceramic-white", 0.082, 0.122, 0.225, z=0.006, wall=0.007, flutes=22, segments=132, role="shell"); soil(0.205, 0.112, 10, role="shell"); B, S = Green(), Green(); r = random.Random(7)
    for k, (h, reach, l, turn) in enumerate(((0.275, 0.045, 0.250, 0.0), (0.225, 0.085, 0.265, 0.3), (0.200, 0.105, 0.250, -0.3), (0.165, 0.120, 0.225, 0.2), (0.120, 0.125, 0.200, -0.2), (0.150, 0.080, 0.185, 0.4), (0.075, 0.115, 0.160, 0.1), (0.250, 0.075, 0.210, -0.4), (0.100, 0.130, 0.170, 0.3))):
        a = k * GOLD + 0.9; out = Vector((math.cos(a), math.sin(a), 0)); foot = out * 0.014 + UP * 0.198; tip = out * reach + UP * (0.205 + h); end, d = S.stalk([foot, foot + UP * h * 0.6 + out * reach * 0.05, tip], 0.0072, 0.0034, 8, 9); f = out * (0.55 + 0.15 * k / 6) + UP * (0.75 - 0.10 * k) + Vector((-out.y, out.x, 0)) * turn * 0.4; B.leaf(end, f, UP - out * 0.6 + Vector((-out.y, out.x, 0)) * turn, l, l * r.uniform(0.44, 0.50), PADDLE, r.randrange(999), nx=4, ny=14, fold=r.uniform(0.18, 0.34), droop=r.uniform(0.7, 1.25), wave=0.022, ripples=5, thick=0.0007)
    B.done("leaves", "leaf-paddle", role="shell"); S.done("stalks", "stem-green", role="shell")
