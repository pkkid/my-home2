"""The giant armored suit on the mantel, half a meter tall, dark red with gold: helmet closed (owner), hands open to the front. After the photo of the mantel, without any printed marks."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *

R, G, D, K = "dark-red", "gold", "dark-gray", "black"


def torso(k):
    k.taper(292, 392, (92, 62), (128, 78), K, 12); k.box(-52, -30, -20, 44, 385, 432, K); k.box(30, 52, -20, 44, 385, 432, K); k.box(-56, 56, 26, 43, 330, 424, K)
    for s in (-1, 1):
        def chest(u, v):                                       # one half of the breastplate: it bulges, and its upper inner corner is cut away for the neck
            a = u if s > 0 else 1 - u; inner = 5.5 + 34 * max(0, (v - 0.52) / 0.48) ** 1.15; outer = 78 + 12 * math.sin(math.pi * min(1, v * 0.9 + 0.12)) - 6 * (1 - v); x = inner + (outer - inner) * a; b = x / 90
            return (s * x, -54 - 13 * math.sin(math.pi * (0.16 + 0.70 * v)) * (1 - 0.35 * b) + 40 * b ** 3.2, 318 + 72 * v + 7 * b * (1 - v) - 6 * (1 - v) * (0.4 - abs(b - 0.4)))
        k.tiles(chest, [0, 0.27, 0.52, 0.78, 1], [0, 0.20, 0.42, 0.62, 0.81, 1], R, thick=8)
        for a in (0.10, 0.24, 0.38, 0.52, 0.66, 0.80):
            p, q = Vector(chest(a if s > 0 else 1 - a, 0.10)), Vector(chest(a if s > 0 else 1 - a, 0.13)); k.knob(p.x, p.z, p.y - 0.1, R)
        p = chest(0.62 if s > 0 else 0.38, 0.71); k.rod((p[0], p[1] + 1, p[2]), (p[0], p[1] - 2.4, p[2]), 3.4, G, 12)
        def flank(u, v): a = u if s > 0 else 1 - u; return (s * (84 + 7 * math.sin(math.pi * v) - 6 * (1 - v)), (-22 + 62 * a), 322 + 68 * v)
        k.tiles(flank, 3, 4, R, thick=5)
        def under(u, v): a = u if s > 0 else 1 - u; x = 12 + (66 - 14 * (1 - v)) * a; return (s * x, -50 + 26 * (x / 78) ** 2.4 + 10 * (1 - v), 293 + 23 * v)
        k.tiles(under, 4, [0, 0.5, 1], lambda u, v: R if v < 0.5 else ("dark-gray" if int(u * 8) % 2 else R), thick=6)
        # the gold V under the neck, and the gold strip on both sides of the gap
        with k.along((s * 4.5, -69, 364), (s * 27, -58, 392)) as L: k.box(-3.8, 3.8, -2.5, 3, 0, L, G); k.box(-5.4 - (s < 0) * -7.4, -3.4 - (s < 0) * -5.4 + (s < 0) * 1.4, -1, 4, 0, L - 3, "steel")
        k.box(s * 4.6 - 2.1, s * 4.6 + 2.1, -69.5, -58, 330, 349, G); k.box(s * 4.6 - 2.1, s * 4.6 + 2.1, -70.5, -58, 349.4, 364, G)
        # shoulder blocks beside the neck
        def yoke(u, v): a = u if s > 0 else 1 - u; x = 34 + 60 * a; t = v * 2.05; return (s * x, -51 + 9 * min(1, v * 2) - 1 + max(0, v - 0.45) * 92 + 9 * a, 393 + 41 * min(1, v / 0.45) ** 0.85 + 9 * math.sin(math.pi * max(0, v - 0.45) / 0.9) - 9 * max(0, v - 0.75) - 5 * a)
        k.tiles(yoke, [0, 0.34, 0.68, 1], [0, 0.16, 0.24, 0.45, 0.62, 0.80, 1], lambda u, v: D if 0.16 < v < 0.24 else R, thick=7)
        k.box(s * 34 - 3, s * 34 + 3, -44, 40, 392, 434, R)
        for x in (50, 66): k.box(s * x - 3.6, s * x + 3.6, -56, -46, 388, 402, G)
        k.box(s * 57 - 4.6, s * 57 + 4.6, -47, -30, 426, 441, G); k.box(s * 57 - 3.4, s * 57 + 3.4, -47.6, -46, 428, 436, "bone", 0.2)
        for a in (0, 1, 2, 3): k.rod((s * (42 + a * 9), -48.5, 401.5), (s * (47 + a * 9), -48.5, 401.5), 2.3, "steel", 8)
        def back(u, v): a = u if s < 0 else 1 - u; return (s * (4 + 80 * a), 48 + 12 * math.sin(math.pi * v) * (1 - 0.5 * a) - 9 * a, 306 + 126 * v)
        k.tiles(lambda u, v: back(1 - u if s > 0 else 1 - u, v) if False else back(u, v), 4, 6, R, thick=6)
        with k.at(s * 34, 60, 384, rx=14): k.rod((0, 0, -16), (0, 0, 12), 10, D, 16); k.rod((0, 0, -20), (0, 0, -16), 12, G, 16)
        # gold clips at the waist
        k.limb((s * 67, -31, 314), (s * 61, -36, 288), [(0, 9, 9), (0.45, 9, 9), (1, 7, 8)], G, 1); k.limb((s * 34, -50, 291), (s * 63, -47, 297), [(0, 8, 8), (0.5, 10, 8), (1, 10, 8)], G, 1); k.rod((s * 33, -52, 288), (s * 33, -44, 288), 6.5, D, 12)
    k.box(-6, 6, -58, -40, 318, 392, K); k.rod((0, -62, 341), (0, -56, 341), 3, "steel", 10); k.box(-11, 11, -56, -40, 306, 322, D)
    with k.at(0, -55, 314, rx=90): k.dome(9.5, "azure", 4, 18, 4)
    k.box(-32, 32, -36, 30, 394, 398, D); k.box(-24, 24, 18, 28, 398, 430, "steel"); k.box(-28, 28, 26, 32, 398, 438, R)
    for x in (-14, 0, 14): k.box(x - 4, x + 4, -10, 4, 397, 402, "black")
    # the helmet, closed: a wide round head low between the shoulders, with a gold face
    k.taper(396, 412, (44, 40), (48, 44), D, 6)
    def skull(u, v): a = 2 * math.pi * u; t = math.pi / 2 * v; r = math.cos(t) ** 0.72; return (31 * r * math.sin(a), -8 - 33 * r * math.cos(a) * (1 if math.cos(a) > 0 else 0.92), 418 + 45 * math.sin(t))
    with k.at(0, -8, 0): k.taper(406, 440, (50, 52), (52, 54), K, 14)
    k.tiles(lambda u, v: skull(u - 0.5 / 14, v), 14, [0, 0.2, 0.4, 0.6, 0.8, 1], lambda u, v: None if min(u, 1 - u) < 0.12 and v < 0.6 else R, thick=5, skip=None)
    def jaw(u, v): a = 2 * math.pi * u; r = 0.80 + 0.20 * v; return (31 * r * math.sin(a), -8 - 33 * r * math.cos(a), 402 + 16 * v)
    k.tiles(lambda u, v: jaw(u - 0.5 / 14, v), 14, 1, lambda u, v: None if min(u, 1 - u) < 0.12 else R, thick=5)
    for s in (-1, 1):
        o = lambda pts: [(s * x, z) for x, z in pts]
        k.plate(o([(0.2, 402), (9, 402), (15, 409), (17, 421), (4, 419), (0.2, 416)]), -43.5, -32, G, 0.8); k.plate(o([(0.2, 427), (4, 426), (20, 429), (20, 441), (14, 449), (0.2, 452)]), -43.5, -30, G, 0.8)
        k.plate(o([(4.2, 420.4), (17.5, 422.4), (19, 427.6), (4.4, 424.8)]), -40.8, -34, "light-blue", 0.4); k.box(s * 2 - 2.0, s * 2 + 2.0, -42.4, -34, 416, 427, G); k.box(s * 7 - 5, s * 7 + 5, -43.9, -42, 407.6, 408.6, K, 0.1)
        k.rod((s * 29, -10, 424), (s * 34.5, -10, 424), 8, G, 16)
    k.box(-4, 4, -45, -34, 446, 458, R, 0.8)


def middle(k):
    k.taper(232, 294, (72, 50), (88, 60), K, 8); k.taper(182, 234, (36, 34), (66, 46), K, 6)
    def belly(u, v): x = -19 + 38 * u; return (x * (1 - 0.15 * v), -44 - 9 * math.sin(math.pi * (0.2 + 0.7 * v)) + abs(x) * 0.10, 246 + 50 * v)
    k.tiles(belly, 1, [0, 0.16, 0.32, 0.48, 0.64, 0.8, 1], R, thick=8)
    for s in (-1, 1):
        o = lambda pts: [(s * x, z) for x, z in pts]
        k.plate(o([(20, 247), (34, 252), (48, 282), (40, 293), (20, 293)]), -44, -20, R, 1); k.plate(o([(20, 217), (32, 224), (36, 250), (20, 246)]), -46, -18, R, 1); k.plate(o([(37, 262), (52, 268), (58, 292), (50, 290)]), -34, 20, D, 1)
        k.plate(o([(14, 183), (30, 192), (38, 218), (30, 224), (14, 214)]), -42, 20, R, 1); k.plate(o([(16, 178), (27, 181), (31, 191), (16, 183)]), -36, 18, "warm-gray", 1)
    def cup(u, v): x = (-1 + 2 * u) * (13 + 12 * v); return (x, -47 - 7 * math.sin(math.pi * (0.15 + 0.75 * v)) + abs(x) * 0.16, 178 + 68 * v)
    k.tiles(cup, [0, 0.2, 0.8, 1], [0, 0.22, 0.42, 0.68, 0.84, 1], R, thick=8)
    k.box(-13, 13, -58.5, -48, 203, 212, G, 0.7); k.box(-7, 7, -55.5, -48, 193, 199.5, "steel", 0.5)
    k.taper(180, 250, (34, 10), (60, 14), R, 3) if False else None
    with k.at(0, 24, 0): k.taper(182, 292, (36, 16), (78, 26), R, 5)


def leg(k, s, hip, knee, ankle, foot, turn):
    k.rod((hip[0] - s * 14, hip[1], hip[2]), (hip[0] + s * 8, hip[1], hip[2]), 15, D, 16)
    with k.along(knee, hip) as L:
        k.taper(6, L - 4, (34, 38), (30, 36), K, 5)
        for z in range(int(L * 0.42), int(L - 10), 7): k.box(-14, 14, -21.5, -17, z, z + 4, D, 0.3)
        def thigh(u, v): a = math.radians(-64 + 150 * u) if s < 0 else math.radians(64 - 150 * (1 - u)); a = math.radians(-20 + 118 * u) if s < 0 else math.radians(-98 + 118 * u); r = 25 + 4 * math.sin(math.pi * v); return (r * math.sin(a), -r * math.cos(a), 12 + (L * 0.78 - 12) * v)
        k.tiles(thigh, 4, [0, 0.16, 0.36, 0.58, 0.8, 1], lambda u, v: R if v > 0.16 else "dark-tan", thick=5)
        def outer(u, v): a = math.radians(-98 + 66 * u) if s < 0 else math.radians(32 + 66 * u); r = 27 + 6 * math.sin(math.pi * v); return (r * math.sin(a), -r * math.cos(a), L * 0.22 + L * 0.66 * v * (1 - 0.18 * ((1 - u) if s > 0 else u)))
        k.tiles(outer, 2, [0, 0.4, 0.75, 1], lambda u, v: "sand" if (u > 0.5) == (s > 0) else G, thick=4)
        def rear(u, v): a = math.radians(105 + 150 * u); r = 25; return (r * math.sin(a), -r * math.cos(a), 10 + (L * 0.8 - 10) * v)
        k.tiles(rear, 4, 4, R, thick=5)
        for z in (0.44, 0.60): k.box(s * -9 - 5, s * -9 + 5, -29, -20, L * z, L * z + 6, G)
    x, y, z = knee
    with k.at(x, y, z, rz=turn):
        k.rod((-22, 0, 0), (22, 0, 0), 17, D, 18)
        with k.at(0, -17, 0, rx=90): k.turn([(0, 0), (17, 0), (17, 7), (15.5, 8.5), (13, 8.5), (13, 7)], K, 24); k.turn([(12.8, 0), (12.8, 9.2), (12, 10), (0, 10)], "bone", 24)
        for q in (-1, 1): k.box(q * 13 - 5, q * 13 + 5, -26, -14, 12, 18, "dark-tan"); k.plate([(q * 17, -14), (q * 25, -8), (q * 25, 12), (q * 17, 17)], -22, 10, R, 1)
    with k.along(ankle, knee) as L:
        k.taper(2, L - 8, (36, 38), (30, 34), K, 5)
        def shin(u, v): a = math.radians(-84 + 168 * u); r = 29 + 5 * math.sin(math.pi * (0.15 + 0.6 * v)); return (r * math.sin(a) * 1.02, 2 - r * math.cos(a), 4 + (L * 0.80 - 4) * v - 9 * v * abs(u - 0.5))
        k.tiles(shin, [0, 0.2, 0.36, 0.64, 0.8, 1], [0, 0.22, 0.5, 0.76, 1], lambda u, v: G if 0.36 < u < 0.64 and v < 0.22 else R, thick=5)
        def calf(u, v): a = math.radians(100 + 160 * u); r = 30 + 6 * math.sin(math.pi * v); return (r * math.sin(a), 2 - r * math.cos(a), 4 + L * 0.72 * v)
        k.tiles(calf, 4, 3, lambda u, v: G if 0.25 < u < 0.75 and v > 0.7 else R, thick=5); k.box(-s * -31 - 3, -s * -31 + 3, -6, 14, L * 0.10, L * 0.55, G)
    x, y = foot
    with k.at(x, y, 0, rz=turn):
        k.taper(0, 15, (62, 76), (56, 68), K, 8); k.taper(15, 40, (54, 64), (40, 42), R, 7, off=(0, 5))
        for i in (-1, 0, 1): k.taper(0.6, 21, (18.6, 26), (17, 15), R, 2, off=(0, 5)) if False else None
        for i in (-1, 0, 1):
            with k.at(i * 20, -39 + abs(i) * 5, 0, rz=i * -9): k.taper(0.4, 20, (18, 28), (16.5, 15), R, 2, off=(0, 6)); k.box(-7, 7, -14.4, -8, 2, 8, D)
        for q in (-1, 1): k.box(q * 31 - 4, q * 31 + 4, -14, 26, 3, 24, R); k.box(q * 34 - 2, q * 34 + 2, -6, 14, 8, 18, G)
        k.taper(0.4, 24, (44, 20), (36, 12), R, 3) if False else None
        with k.at(0, 40, 0): k.taper(0.4, 26, (46, 18), (38, 12), R, 3)


def arm(k, s, shoulder, elbow, wrist, spread):
    x, y, z = shoulder
    k.rod((x - s * 20, y, z), (x + s * 8, y, z), 14, D, 16)
    k.limb(shoulder, elbow, [(0, 24, 26), (0.5, 28, 28, D), (1, 26, 28, K)], D, 4)
    # the shoulder shield: a wing of plates over the upper arm
    with k.at(x + s * 6, y - 2, z + 6, ry=s * 24):
        def cap(u, v): a = u if s > 0 else 1 - u; return (s * (-16 + 58 * a), -34 + 66 * v + 6 * a, 22 + 9 * math.sin(math.pi * v) - 26 * a ** 2.2)
        k.tiles(cap, [0, 0.3, 0.6, 1], 4, R, thick=6)
        def lip(u, v): a = u if s > 0 else 1 - u; return (s * (-16 + 58 * a), -35 + 6 * a, -4 - 14 * a + (26 - 11.5 * a ** 2.2 + 0 * a) * v)
        k.tiles(lip, [0, 0.3, 0.6, 1], 2, R, thick=5); k.box(s * 6 - 4, s * 6 + 4, -20, 16, 28, 33, G)
    ex, ey, ez = elbow; k.rod((ex - 17, ey, ez), (ex + 17, ey, ez), 14, D, 16)
    with k.along(elbow, wrist, front=(0, 0, -1)) as L:
        with k.at(0, 0, 0): k.turn([(18, 4), (22, 4), (24, 6), (24, 16), (22, 18), (18, 18)], "sand", 24); k.turn([(20, 18), (21, 19), (21, 24), (18, 24)], "dark-gray", 24)
        def sleeve(u, v): a = 2 * math.pi * u; r = 25 + 9 * math.sin(math.pi * (0.1 + 0.62 * v)); return (r * math.cos(a), r * math.sin(a), 23 + (L - 22) * v)
        k.turn([(18, 20), (24, 24), (27, L - 2), (0, L - 1)], K, 16); k.tiles(sleeve, 10, 4, lambda u, v: G if v > 0.75 and u > 0.5 else R, thick=5)
        for q in (-1, 1): k.box(q * 35 - 2.5, q * 35 + 2.5, -8, 12, L * 0.42, L - 2, G)
    # the open hand: palm to the front, fingers up
    x, y, z = wrist
    with k.at(x, y, z, rz=spread, rx=-8):
        def half(u, v): a = math.pi * (1 + u); r = 24 + 6 * v; return (r * math.cos(a), -2 - 12 * (1 - v), 2 + r * math.sin(a))
        k.taper(-22, 16, (42, 24), (46, 24), R, 5); k.tiles(half, 7, 1, lambda u, v: "sand" if 0.2 < u < 0.8 else G, thick=6)
        k.taper(-19, -8, (22, 27), (24, 27), K, 2); k.box(-13, 13, -14.5, -11, -5, 9, R); k.box(-7, 7, -15.6, -13, -3, 7, D)
        with k.at(0, -15, 2, rx=90): k.turn([(3.4, 0), (3.4, 2), (1.8, 2), (1.8, 0.6), (0, 0.6)], "steel", 12)
        for i in range(4):                                     # four fingers side by side, all bent the same way
            px = (i - 1.5) * 11.4; k.rod((px - 5, 0, 18), (px + 5, 0, 18), 4.4, "steel", 10)
            with k.at(px, 0, 19, rx=34 + 4 * abs(i - 1.5)):
                k.taper(0, 15, (10.6, 14), (10.2, 13), R, 1.5)
                with k.at(0, 0, 14.6, rx=44): k.taper(0.6, 13.5, (10, 12.4), (9, 9), R, 1.5)
        q = -s
        with k.at(q * 25, -3, 0, ry=q * 42): k.taper(-4, 13, (13, 15), (12, 13), R, 1.5); k.taper(13.4, 28, (11, 12), (9.5, 9), R, 1.5)


def build():
    k = Kit(); torso(k); middle(k)
    leg(k, -1, (-46, -4, 236), (-87, -22, 122), (-122, 6, 34), (-128, 0), -20); leg(k, 1, (46, -4, 236), (82, -22, 122), (108, 6, 34), (114, 0), 18)
    arm(k, -1, (-106, 0, 398), (-148, 0, 352), (-152, -62, 344), -8); arm(k, 1, (106, 0, 398), (148, 0, 346), (166, -60, 330), 14)
    center([k.done()])
