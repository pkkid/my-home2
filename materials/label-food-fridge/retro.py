"""The front of the owner's usual soda in its retro look, drawn by us after the can they showed: white, a red shoulder, green brush letters, a man with a hat and a jug, green hills.
All numbers are places on a flat picture of the front, 403 wide and y down. spot() rolls that picture around the can, so that it looks right from the front."""
import math, random
from PIL import Image, ImageChops, ImageDraw, ImageFont
WHITE, GREEN, RED = "#eff1f3", "#0a7a45", "#dc1826"; MID, HALF = 266.5, 201.5
FAT, THIN = "/usr/share/fonts/urw-base35/URWBookman-Demi.otf", "/usr/share/fonts/urw-base35/NimbusSansNarrow-Bold.otf"

# Brush strokes: x, y, half the width of the brush. Three times as fine as the picture, from (70, 155)
LETTERS = [
    [(95, 90, 14), (90, 180, 18), (86, 290, 17), (94, 426, 14)], [(97, 90, 12), (116, 200, 15), (132, 310, 15), (146, 414, 11)], [(146, 414, 10), (156, 300, 13), (166, 190, 14), (178, 92, 14)], [(178, 92, 14), (192, 200, 18), (200, 300, 18), (205, 414, 15)],      # M
    [(291, 164, 11), (262, 215, 16), (254, 300, 16), (266, 366, 17), (293, 388, 17), (322, 352, 17), (337, 280, 16), (326, 206, 17), (291, 164, 11)],      # o
    [(398, 176, 14), (386, 262, 17), (386, 346, 18), (412, 390, 18), (442, 352, 15), (464, 270, 14), (480, 180, 14)], [(480, 180, 14), (474, 290, 16), (483, 384, 12)],      # u
    [(544, 184, 15), (540, 290, 19), (537, 386, 15)], [(542, 310, 12), (566, 226, 14), (602, 186, 15), (630, 214, 18), (636, 296, 17), (650, 386, 9)],      # n
    [(715, 80, 12), (709, 180, 18), (711, 300, 19), (732, 390, 7)], [(634, 152, 11), (690, 150, 15), (752, 124, 18), (816, 112, 18), (864, 134, 11)],      # t and its roof
    [(780, 240, 11), (800, 194, 15), (834, 174, 15), (857, 210, 17), (856, 300, 17), (858, 382, 13)], [(850, 266, 12), (804, 306, 15), (782, 356, 16), (802, 392, 13), (832, 372, 11), (852, 336, 10)],      # a
    [(931, 170, 13), (928, 270, 16), (939, 370, 12)], [(998, 194, 13), (996, 300, 17), (996, 400, 13)], [(998, 316, 10), (1018, 226, 12), (1044, 198, 13), (1058, 244, 15), (1055, 320, 16), (1056, 394, 13)],      # i, n
    [(105, 592, 9), (126, 536, 13), (190, 490, 16), (270, 490, 20), (332, 540, 23), (348, 630, 21), (318, 730, 20), (266, 806, 19), (226, 846, 12)], [(208, 480, 14), (205, 600, 17), (206, 730, 20), (226, 846, 12)],      # D
    [(418, 652, 10), (464, 604, 13), (484, 550, 15), (456, 526, 13), (424, 566, 17), (408, 634, 18), (420, 706, 20), (456, 740, 19), (494, 712, 16), (518, 654, 7)],      # e
    [(558, 522, 15), (574, 620, 19), (598, 732, 15)], [(598, 732, 13), (620, 630, 14), (638, 528, 16)], [(638, 528, 16), (656, 630, 19), (685, 732, 17)], [(685, 732, 15), (698, 630, 16), (720, 516, 16)]]      # w


def spot(x, y):
    """From the flat picture to the wrap, in meters from the middle of the front and up from its lower edge."""
    a = max(-1.0, min(1.0, (x - MID) / HALF)); z = 0.1015 - (y - 107) / 6250 if y < 570 else 0.02742 - (y - 570) / 8660
    return math.asin(a) * 0.0331, (z - 0.0024) * 1.0146


def curve(pts, n=14):
    """A smooth line through the points, brush width included."""
    out = []; P = [pts[0], *pts, pts[-1]]
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for k in range(n): t = k / n; out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t**3) for p, q, r, s in zip(a, b, c, d)))
    return out + [pts[-1]]


class Front:
    """Draws on a sheet of make.py, with x as the middle of the front."""
    def __init__(f, sheet, x): f.s, f.x = sheet, x; f.k = sheet.k / 6170      # drawing dots for one step of the flat picture
    def at(f, x, y): u, v = spot(x, y); return f.s.p(f.x + u, v)
    def brush(f, pts, color, smooth=True):
        P = [(*f.at(x, y), r * f.k) for x, y, r in (curve(pts) if smooth else pts)]
        for (ax, ay, ar), (bx, by, br) in zip(P, P[1:] or P):
            n = max(1, int(math.hypot(bx - ax, by - ay) / 2))
            for i in range(n + 1): t = i / n; X, Y, R = ax + (bx - ax) * t, ay + (by - ay) * t, ar + (br - ar) * t; f.s.d.ellipse((X - R, Y - R, X + R, Y + R), fill=color)
    def area(f, pts, color): f.s.d.polygon([f.at(*p) for p in pts], fill=color)
    def words(f, t, font, color, x0, x1, y0, y1, fat=0.0, rise=0.0):
        """Fits words between x0 and x1 and between the heights y0 and y1 of their letters. fat swells them, rise lifts the end."""
        F = ImageFont.truetype(font, 400); st = int(400 * fat); L = Image.new("L", (int(F.getlength(t)) + 2 * st * len(t) + 200, 800), 0); D = ImageDraw.Draw(L); q = 100
        for c in t: D.text((q, 100), c, font=F, fill=255, stroke_width=st, stroke_fill=255); q += F.getlength(c) + 1.7 * st
        L = L.crop(L.getbbox())
        n = 60; W, H = L.size
        for i in range(n):                                       # strip by strip, so that they follow the round can
            a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; up = rise * (i + 0.5) / n; X0, Y0 = f.at(a, y0 - up); X1, Y1 = f.at(c, y1 - up); w, h = round(X1) - round(X0), round(Y1 - Y0)
            m = L.resize((w, h), Image.LANCZOS, box=(W * i / n, 0, W * (i + 1) / n, H)); f.s.im.paste(color, (round(X0), round(Y0)), m)


def man(f):
    """The man with the hat, the checked shirt, and the jug that pops its cork through his hat. Five times as fine as the picture, from (275, 270)."""
    at = lambda *p: [(275 + x / 5, 270 + y / 5) for x, y in p]
    line = lambda w, *p, c=GREEN, smooth=True: f.brush([(275 + x / 5, 270 + y / 5, w / 10) for x, y in p], c, smooth)
    area = lambda *p, c=GREEN: f.area([q[:2] for q in curve([(*a, 0) for a in at(*p)] + [(*at(p[0])[0], 0)], 6)], c)
    sharp = lambda *p, c=GREEN: f.area(at(*p), c)
    dot = lambda x, y, r, c=GREEN: line(2 * r, (x, y), (x + 0.1, y), c=c, smooth=False)
    # shirt: a slanted chess board cut to the shape of the body
    body = at((492, 735), (560, 722), (680, 710), (655, 820), (705, 808), (745, 818), (752, 860), (745, 952), (690, 955), (650, 985), (605, 1008), (570, 1025), (520, 1010), (440, 1040), (446, 850), (470, 790)); cut = Image.new("L", f.s.im.size, 0); ImageDraw.Draw(cut).polygon([f.at(*p) for p in body], fill=255); board = Image.new("L", f.s.im.size, 0); B = ImageDraw.Draw(board)
    for i in range(-4, 9):
        for j in range(-3, 9):
            if (i + j) % 2: continue
            q = lambda a, b: (440 + 56 * a - 9 * b, 760 - 9 * a + 60 * b); B.polygon([f.at(*p) for p in at(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1))], fill=255)
    f.s.im.paste(WHITE, (0, 0), cut); f.s.im.paste(GREEN, (0, 0), ImageChops.multiply(cut, board))
    line(9, (680, 712), (664, 780), (652, 822)); line(9, (655, 822), (700, 808), (742, 820), (752, 860), (745, 950)); line(24, (645, 850), (590, 1005), c=WHITE); line(9, (650, 850), (606, 1005)); line(9, (446, 1020), (490, 1040), (520, 1066))
    # head: beard, face, ear, hair
    area((490, 400), (640, 450), (740, 490), (715, 560), (660, 620), (640, 690), (560, 735), (460, 745), (440, 710), (490, 660), (480, 600), (465, 560), (490, 520), c=WHITE)
    line(9, (488, 610), (484, 640), (500, 662), (462, 680), (444, 706), (452, 738), (474, 726), (492, 742), (512, 716), (530, 730), (548, 706), (568, 722), (586, 694), (606, 706), (616, 676), (636, 684), (642, 640), (662, 606), (690, 590)); line(12, (660, 600), (648, 650), (632, 712))
    sharp((622, 470), (650, 482), (742, 490), (742, 530), (722, 535), (728, 560), (704, 590), (676, 604), (700, 560), (704, 522), (684, 504), (664, 512), (640, 526), (646, 500), (628, 500)); area((664, 512), (690, 504), (702, 530), (692, 575), (666, 588), (652, 560), c=WHITE); line(8, (664, 512), (690, 504), (702, 530), (692, 575), (666, 588), (654, 572)); line(8, (668, 550), (684, 532), (680, 562))
    line(9, (505, 532), (474, 544), (470, 574), (494, 598), (532, 594), (556, 570), (552, 548)); line(9, (490, 602), (520, 612), (552, 604), (572, 592)); line(9, (500, 630), (540, 632), (566, 618), (578, 598)); line(8, (572, 588), (582, 602))
    for x, y, w, h in ((534, 494, 13, 30), (578, 514, 15, 34)): line(8, *[(x + w * math.sin(a * math.tau / 12), y - h * math.cos(a * math.tau / 12)) for a in range(13)])
    dot(538, 508, 10); dot(577, 526, 11); line(9, (524, 454), (548, 442), (562, 456)); line(9, (572, 462), (590, 456), (602, 470))
    # hat, with the hole where the cork went through
    area((490, 396), (452, 352), (436, 296), (446, 240), (484, 210), (530, 206), (566, 236), (594, 316), (632, 250), (690, 200), (722, 212), (746, 188), (750, 212), (764, 236), (742, 300), (706, 376), (714, 420), (748, 352), (790, 336), (820, 368), (812, 426), (780, 474), (738, 488), (640, 456), (560, 426)); dot(492, 314, 25, WHITE)
    line(44, (490, 330), (438, 450), c=WHITE); line(8, (492, 308), (424, 444)); line(8, (512, 330), (456, 460)); line(5, (500, 322), (442, 446))
    for a in ((537, 155), (518, 200)), ((552, 158), (534, 204)), ((568, 158), (550, 206)): line(7, *a)
    dot(572, 116, 36); line(20, (566, 100), (580, 108), (566, 122), c=WHITE); dot(502, 168, 11); dot(590, 208, 12); dot(570, 216, 6); dot(592, 252, 11); dot(595, 72, 7)
    # foam and spray above the jug
    puffs = ((372, 474, 36), (344, 512, 34), (420, 494, 36), (424, 540, 32), (386, 520, 40)); [dot(x, y, r + 5) for x, y, r in puffs]; [dot(x, y, r - 4, WHITE) for x, y, r in puffs]; line(12, (386, 512), (420, 530))
    for a in ((364, 548), (352, 586)), ((384, 552), (374, 592)), ((406, 560), (394, 602)): line(8, *a)
    # the jug
    sharp((184, 684), (300, 735), (435, 790), (430, 1000), (345, 1030), (215, 1000), (110, 930), (150, 750), c=WHITE); line(10, (186, 684), (150, 752)); area((180, 684), (194, 640), (240, 625), (318, 642), (338, 628), (326, 596), (345, 598), (400, 616), (430, 640), (426, 672), (412, 694), (440, 732), (436, 812), (372, 778), (290, 736)); sharp((206, 672), (240, 655), (247, 665), (228, 690), c=WHITE); dot(396, 672, 20, WHITE)
    line(22, (70, 905), (118, 968), (220, 1022), (350, 1036), (372, 1000)); line(8, (198, 962), (270, 998), (330, 1004), (352, 984)); sharp((135, 1000), (200, 1092), (222, 1092), (226, 1048), (285, 1044), (318, 1078), (326, 1076), (308, 1042), (362, 1038), (404, 1078), (436, 1078), (446, 1010), (420, 1000), (360, 1026), (220, 1016)); sharp((164, 1004), (208, 1010), (222, 1036), (190, 1036), c=WHITE)
    # hands
    for x, y, a, b in ((126, 772, 38, 22), (102, 812, 42, 23), (98, 854, 40, 23), (98, 898, 38, 26)): e = [(x + a * math.cos(q * math.tau / 14), y + b * math.sin(q * math.tau / 14)) for q in range(15)]; area(*e[:-1], c=WHITE); line(8, *e)
    F = (((376, 798), (420, 836), (432, 910)), ((352, 832), (400, 862), (420, 930)), ((344, 874), (390, 900), (412, 950)), ((318, 938), (366, 930), (400, 960), (420, 1000)))
    for p in F: line(50, *p); line(34, *p, c=WHITE)
    line(30, (420, 860), (428, 930), (418, 980), c=WHITE); line(8, (378, 780), (436, 836), (440, 910), (424, 1000)); line(6, (400, 868), (414, 930)); line(6, (386, 906), (404, 950))


def front(sheet, x):
    f = Front(sheet, x); s = sheet; L, W = x - s.w / 2, s.w; up = lambda y: spot(MID, y)[1]
    s.rect(L, 0, W, s.h, WHITE); s.rect(L, up(107), W, s.h - up(107), RED)
    hills = [(65, 620), (80, 616), (96, 614), (112, 618), (130, 617), (146, 624), (160, 628), (176, 631), (190, 638), (204, 637), (220, 645), (236, 648), (252, 657), (266, 660), (282, 659), (298, 664), (316, 662), (332, 666), (348, 671), (366, 669), (384, 673), (400, 670), (416, 672), (432, 669), (448, 671), (458, 663), (468, 657)]
    P = [(x + spot(*p)[0], spot(*p)[1]) for p in hills]; P[0], P[-1] = (L, up(640)), (L + W, up(640)); r = random.Random(4); R = []
    for (a, b), (c, d) in zip(P, P[1:]): n = max(1, round((c - a) / 0.0012)); R += [(a + (c - a) * i / n, b + (d - b) * i / n + (r.uniform(-0.00035, 0.00035) if i else 0)) for i in range(n)]
    s.poly([(L, 0), *R, P[-1], (L + W, 0)], GREEN); s.rect(L, 0, W, up(711), RED); s.rect(L, 0, W, up(734), WHITE)
    f.words("Ya-hooo!", FAT, RED, 146, 258, 177, 199, 0.02, 8)
    for l in LETTERS: f.brush([(70 + a / 3, 155 + b / 3, r / 2.3) for a, b, r in l], GREEN)
    man(f); f.words("throwback", FAT, RED, 100, 423, 485, 531, 0.045); T = (("MADE WITH", GREEN, 174, 307), ("REAL", RED, 316, 370), ("SUGAR", GREEN, 379, 435))
    for t, c, a, b in T: f.words(t, THIN, c, a, b, 538, 564)
