"""The skin of a carved garden pot, once around (u) and from the foot to the shoulder (v): tan clay with leaves and two flowers cut into it by hand, red wash that
ran down from the rim. Also `terracotta-red-wash` for its rim, saucer, and inside.

    uv run -q --with numpy --with scipy --with opencv-python-headless materials/terracotta-carved/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
BY = "drawn by materials/terracotta-carved/make.py"; W, H, SW, SH = 3072, 672, 1.28, 0.28; k = W / SW; r = np.random.default_rng(8)
groove, fill, tint = np.zeros((H, W), np.float32), {}, np.zeros((H, W), np.float32)
P = lambda x, y: (x * k, H - y * k)                                       # meters around and up to pixels


def line(pts, w, img, v=1.0):
    p = np.array(pts, np.float32)
    for dx in (-W, 0, W): cv2.polylines(img, [np.round((p + (dx, 0)) * 16).astype(np.int32)], False, float(v), max(1, int(round(w * k))), cv2.LINE_AA, 4)


def area(pts, img, v=1.0):
    p = np.array(pts, np.float32)
    for dx in (-W, 0, W): cv2.fillPoly(img, [np.round((p + (dx, 0)) * 16).astype(np.int32)], float(v), cv2.LINE_AA, 4)


def leaf(x, y, a, L, w, bend=0.3):
    """An outline, a midrib, and slanting cuts on both sides."""
    t = np.linspace(0, 1, 40); an = a + bend * (t - .5) * 2; cx = x + np.cumsum(np.cos(an)) * L / 40; cy = y + np.cumsum(np.sin(an)) * L / 40; hw = w / 2 * np.sin(np.pi * t ** .8) ** .9; nx, ny = -np.sin(an), np.cos(an); A = [P(cx[i] + nx[i] * hw[i], cy[i] + ny[i] * hw[i]) for i in range(40)]; B = [P(cx[i] - nx[i] * hw[i], cy[i] - ny[i] * hw[i]) for i in range(40)]
    area(A + B[::-1], groove, 0); line(A + B[::-1] + A[:1], .0017, groove); line([P(cx[i], cy[i]) for i in range(40)], .0017, groove); area(A + B[::-1], tint, .55)
    for q in np.linspace(.14, .86, 8):
        i = int(q * 39)
        for s in (-1, 1): m = .82 * hw[i]; f = .011; line([P(cx[i], cy[i]), P(cx[i] + np.cos(an[i]) * f + s * nx[i] * m, cy[i] + np.sin(an[i]) * f + s * ny[i] * m)], .0012, groove)


def flower(x, y, R, key, turn):
    m = np.zeros((H, W), np.float32)
    for i in range(5):
        a = turn + i * 2 * np.pi / 5; q = np.linspace(0, 2 * np.pi, 40); px, py = x + np.cos(a) * R * .56, y + np.sin(a) * R * .56; u, v = np.cos(q) * R * .50, np.sin(q) * R * .40; pts = [P(px + np.cos(a) * i1 - np.sin(a) * j1, py + np.sin(a) * i1 + np.cos(a) * j1) for i1, j1 in zip(u, v)]; area(pts, m); area(pts, groove, 0); line(pts + pts[:1], .0022, groove)
        for d in (-.28, 0, .28): line([P(x + np.cos(a + d) * R * .32, y + np.sin(a + d) * R * .32), P(x + np.cos(a + d * .8) * R * .80, y + np.sin(a + d * .8) * R * .80)], .0013, groove)
    q = np.linspace(0, 2 * np.pi, 30); c = [P(x + np.cos(t) * R * .24, y + np.sin(t) * R * .24) for t in q]; area(c, groove, 0); area(c, m); line(c, .0024, groove); fill[key] = np.maximum(fill.get(key, 0), m)


for s in range(4): line([P((s + .5) * SW / 4 - .16 + i * .008, .062 + .012 * np.sin(i * 2 * np.pi / 20)) for i in range(41)], .0018, groove)
for s in range(4):                                                        # each side has its own arrangement of the same motifs
    x = (s + .5) * SW / 4; j = lambda a: r.uniform(-a, a)
    leaf(x - .130 + j(.01), .080 + j(.01), 1.25 + j(.2), .125, .052, .35); leaf(x - .020 + j(.01), .115 + j(.01), 2.75 + j(.15), .100, .044, -.35); leaf(x + .005 + j(.01), .075, .15 + j(.2), .115, .046, .40); leaf(x + .118 + j(.01), .180 + j(.01), -1.3 + j(.2), .100, .044, .30); leaf(x - .150 + j(.01), .235, -.5 + j(.2), .095, .040, -.3)
    flower(x + .055 + j(.012), .205 + j(.006), .044, "yellow" if s % 2 == 0 else "orange", r.uniform(0, 6)); flower(x - .062 + j(.01), .058 + j(.005), .032, "orange" if s % 2 == 0 else "yellow", r.uniform(0, 6))
soft = lambda a, s: ndimage.gaussian_filter(a, s, mode=("nearest", "wrap")); g = soft(np.clip(groove, 0, 1), 1.5)
y = 1 - (np.mgrid[0:H, 0:W][0] + .5) / H; wide = lambda big, small, seed, **a: cloud((H, W), k, seed, big, small, **a); blot, fine, run = wide(.25, .02, 1), wide(.02, .001, 2, slope=.4), wide(.12, .004, 3, stretch=7, turn=90)
c = lin(ramp(blot * .7 + fine * .35, [(-2.2, "#94704a"), (-.6, "#ab8659"), (.6, "#bd9a6b"), (2.2, "#cdae82")])); red = lin(rgb("#9a4636")); wash = np.clip(step(.62, 1.08, y + .13 * run + .05 * blot) * .70 + .14 * step(.6, 1.6, blot), 0, 1); c = mix(c, red, wash * (.72 + .10 * fine)); c = mix(c, lin(rgb("#8f8a4e")), np.clip(soft(tint, 3), 0, 1) * .28)
for key, h in (("yellow", "#c9a035"), ("orange", "#c5703a")): c = mix(c, lin(rgb(h)), np.clip(soft(fill[key], 2) * (.86 + .1 * fine), 0, 1))
c = mix(c, lin(rgb("#4a2f1d")), np.clip(g * 1.15, 0, 1) * .80); c = c * (1 + .05 * fine)[..., None]
height = -.0016 * g + .00016 * fine + .0004 * blot + .0007 * soft(np.maximum(fill["yellow"], fill["orange"]), 5)
save("terracotta-carved", srgb(c), relief(height, k, .8), np.clip(.66 + .05 * fine + .10 * g, 0, 1), (SW, SH), "Hand carved terracotta, once around the pot", BY, "Original work", round(k))
n = 768; q = 768 / .3; b1, f1, s1 = cloud((n, n), q, 11, .15, .01), cloud((n, n), q, 12, .02, .001, .4), cloud((n, n), q, 13, .2, .003, .8, 9)
c = lin(ramp(b1 * .6 + s1 * .5 + f1 * .25, [(-2.2, "#64302a"), (-.5, "#88443a"), (.7, "#9c5445"), (2.3, "#b98a68")])); save("terracotta-red-wash", srgb(c), relief(.0002 * f1 + .0003 * s1, q, .8), np.clip(.62 + .04 * f1, 0, 1), (.3, .3), "Red washed terracotta", BY, "Original work", round(q))
