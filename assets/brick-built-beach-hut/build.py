"""The beach hut: posts, a counter, a roof of slats, a palm tree, a surfboard, and an orange boat in front."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


def build():
    k = Kit(); B, T = "brown", "tan"
    for x in (-34, 34):
        for y in (-22, 26): k.box(x - 4, x + 4, y - 4, y + 4, 2, 84, B); k.rod((x, y, 0), (x, y, 3), 10, "azure", 18)
    for q in range(6): k.box(-42, 42, -30 + q * 10.4, -30 + q * 10.4 + 10, 16, 20, "dark-tan" if q % 2 else T)
    k.box(-32, 32, -21, -15, 34, 38, T); [k.box(-30 + q * 10, -28 + q * 10, -19, -17, 20, 34, B) for q in range(7)]; k.box(-38, 38, -26, -20, 78, 84, B); k.box(-38, 38, 22, 28, 78, 84, B); k.box(-34, 34, 24, 26, 40, 78, "dark-tan"); k.box(-28, 28, 12, 23, 20, 42, B)
    for x, c in ((-20, "purple"), (-8, "lime"), (6, "orange"), (18, "red")): k.rod((x, 16, 42), (x, 16, 50), 3.4, c, 10); k.rod((x, 16, 50), (x, 16, 53), 1.6, c, 8)
    for x in (-16, 14): k.rod((x, -32, 20), (x, -32, 28), 2.2, "gray", 10); k.rod((x, -32, 28), (x, -32, 32), 6.4, "red", 16)
    for s in (-1, 1):
        with k.at(0, 2, 107, ry=s * 32):
            for q in range(6): a, b = sorted((s * (q * 9.4), s * (q * 9.4 + 9))); k.box(a, b, -40 + (q % 2) * 2, 40 - (q % 2) * 3, -4, 0, T if q % 3 else "cream", 0.6)
            for y in (-34, -12, 12, 33): a, b = sorted((s * 2, s * 55)); k.box(a, b, y - 2.4, y + 2.4, -0.2, 2.4, "dark-tan" if y % 24 else "rust", 0.5)
    k.rod((0, -40, 109), (0, 43, 109), 3, B, 10); [k.plate([(-30, 84), (30, 84), (0, 104)], y - 1, y + 1, "dark-tan", 0.2) for y in (-26, 28)]
    with k.at(46, -18, 2, rx=-8, rz=20): k.plate([(-5, 0), (5, 0), (9, 16), (9.4, 34), (5, 54), (0, 62), (-5, 54), (-9.4, 34), (-9, 16)], -1.6, 1.6, "azure", 0.6); k.box(-1, 1, -2, -1, 4, 56, "white", 0.2)
    P = [(-56, 4, 0), (-57, 4, 16), (-59, 3, 32), (-60, 2, 48), (-59, 1, 62)]                 # the palm
    for a, b in zip(P, P[1:]): k.limb(a, b, [(0, 8, 8), (0.8, 9.6, 9.6), (1, 7, 7)], B, 2)
    for q in range(7):
        t = 2 * math.pi * q / 7 + 0.3; c, s_ = math.cos(t), math.sin(t); L = [(0, 62), (12, 68), (24, 64), (34, 52)]
        for i, (a, b) in enumerate(zip(L, L[1:])): k.limb((-59 + a[0] * c, 1 + a[0] * s_, a[1]), (-59 + b[0] * c, 1 + b[0] * s_, b[1]), [(0, (6, 13, 11)[i], 1.6), (1, (13, 11, 2)[i], 1.4)], "green" if q % 2 else "dark-green", 0.3, front=(0, 0, 1))
    k.rod((-59, 1, 60), (-59, 1, 66), 5, B, 12)
    for q in range(5):                                         # the walk to the right
        with k.at(42 + q * 9, -34 - q * 4, 9 - q * 0.8, rz=-24): k.box(-4.2, 4.2, -11, 11, 0, 3, "dark-tan" if q % 2 else T)
    for x, y in ((48, -28), (74, -58)): k.rod((x, y, 0), (x, y, 9), 3, B, 10); k.rod((x, y, 0), (x, y, 2.6), 8, "azure", 16)
    k.person(70, -46, 9, -14, shirt="white", legs="ink", hat="yellow", band="red")
    def side(t, v): w = 15 * math.sin(math.pi * min(1, 0.16 + t * 0.70)) ** 0.7; return w * (0.72 + 0.28 * v)
    with k.at(-12, -66, 0, rz=-6):                             # the boat
        rings = [];
        for t in [q / 10 for q in range(11)]: x = -36 + 72 * t; rings.append((x, side(t, 1), side(t, 0)))
        out = [(x, -w) for x, w, _ in rings] + [(x, w) for x, w, _ in rings[::-1]]; low = [(x * 0.94, -w) for x, _, w in rings] + [(x * 0.94, w) for x, _, w in rings[::-1]]; ins = [(x * 0.92, y * 0.80) for x, y in out]; f = lambda p, z: [(x, y, z) for x, y in p]
        k.hull([f(low, 0), f(out, 13), f(ins, 13), f([(x * 0.98, y * 0.9) for x, y in ins], 3)], "orange"); k.box(-12, -6, -12, 12, 8, 10, "rust"); k.box(12, 18, -12, 12, 8, 10, "rust"); k.rod((-20, -6, 12), (22, 6, 13), 1.4, B, 8)
        with k.at(4, 2, 6): k.turn([(0, 0), (9, 0), (9, 1.2), (5.6, 1.4), (5.4, 5), (0, 6.4)], "yellow", 16)
    center([k.done()])
