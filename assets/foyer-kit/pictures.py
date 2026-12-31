"""The wall pictures of the foyer, stairs, upstairs hall, and study of the second house. Real ones are straightened out of the owner's videos (only on the owner's
computer, build/frames), the others are stand-ins painted here: too blurred in the videos, or family photos, which are never shown.

    uv run -q --with opencv-python-headless --with numpy --with scipy python assets/foyer-kit/pictures.py [name ...]"""
import json, pathlib, sys
import cv2, numpy as np
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parents[2]; PPM = 1400
OWN = ("the owner's wall art, straightened from a video frame, cropped to the picture", "owner's artwork, only for this walkthrough"); MINE = ("made for this project (assets/foyer-kit/pictures.py)", "Original work")
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
def noise(rng, h, w, s, sx=None): a = ndimage.gaussian_filter(rng.normal(0, 1, (h, w)).astype(np.float32), (s, sx or s), mode="wrap"); return a / (a.std() + 1e-9)
def mix(a, b, t): return a * (1 - t[..., None]) + np.asarray(b) * t[..., None]


def write(name, a, size, how, rough=0.6):
    out = ROOT / "materials" / f"art-{name}"; out.mkdir(exist_ok=True); cv2.imwrite(str(out / "color.jpg"), (np.clip(a, 0, 1)[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    (out / "material.json").write_text(json.dumps({"id": f"art-{name}", "color": "#ffffff", "roughness": rough, "metallic": 0, "size_m": list(size), "texels_per_m": round(a.shape[1] / size[0]), "files": {"color": "color.jpg"}, "source": how[0], "license": how[1]}, indent=2) + "\n"); print(name, a.shape[1], "x", a.shape[0])


def take(video, frame, corners, size, white=None, black=0.02, sharp=0.6, inset=0.006):
    """corners: top left, top right, bottom right, bottom left, in pixels of the frame. white: what the brightest paper measures, so that it can be made paper white."""
    a = cv2.imread(str(ROOT / f"build/frames/{video}/{frame:04d}.jpg"))[..., ::-1].astype(np.float32) / 255; W, H = round(size[0] * PPM), round(size[1] * PPM); i = inset
    P = np.float32(corners); D = np.float32([[-i * W, -i * H], [W * (1 + i), -i * H], [W * (1 + i), H * (1 + i)], [-i * W, H * (1 + i)]]); a = np.clip(cv2.warpPerspective(a, cv2.getPerspectiveTransform(P, D), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)
    a = ndimage.median_filter(a, (3, 3, 1)); s = W / np.hypot(*(P[1] - P[0])); b = cv2.GaussianBlur(a, (0, 0), 1.3 * s); a = a + (a - b) * sharp
    if white: a = (a - black) / (rgb(white) - black) * 0.93
    return np.clip(a + noise(np.random.default_rng(3), H, W, 0.7)[..., None] * 0.006, 0, 1)


# ---------------------------------------------------------------- the real ones

def red_tree(): s = (1.52, 0.51); write("hall-red-tree", take("upstairs", 11, [(89, 214), (1264, 231), (1300, 606), (6, 606)], s, "#dcdcdc", sharp=0.5), s, OWN)
def winter_path(): s = (0.68, 0.45); write("hall-winter-path", take("basement", 7, [(658, 231), (1698, 154), (1688, 835), (709, 872)], s, "#f4f0ea", 0.01), s, OWN)
def lake_tree(): s = (0.225, 0.31); write("hall-lake-tree", take("basement", 7, [(207, 332), (506, 310), (557, 784), (261, 795)], s, "#d8e6ec", 0.02), s, OWN)
def daisy(): s = (0.35, 0.24); write("hall-daisy", take("upstairs", 39, [(742, 365), (1171, 356), (1168, 639), (760, 662)], s, "#e2e6e6", 0.05), s, OWN)
def waterfall(): s = (0.80, 0.43); write("study-waterfall", take("main", 167, [(349, 570), (732, 558), (738, 769), (355, 828)], s, "#e6dcd4", 0.03, 0.9) ** 0.72, s, OWN)


def forest():
    s = (0.46, 0.32); a = take("basement", 22, [(544, 304), (1364, 264), (1307, 705), (643, 844)], s, "#e8e2dc", 0.03); h, w = a.shape[:2]
    def patch(x0, x1, y0, y1, dx, soft=0.012):                    # the window mirrored in the glass is covered with the woods beside it
        m = np.zeros((h, w), np.float32); m[int(max(y0, 0) * h):int(y1 * h), int(max(x0, 0) * w):int(x1 * w)] = 1; m = cv2.GaussianBlur(m, (0, 0), soft * w, borderType=cv2.BORDER_REPLICATE); b = np.roll(a, -int(dx * w), 1); return mix(a, b, m)
    a = patch(0.312, 0.392, -0.1, 1.1, 0.086); write("hall-forest", a, s, OWN, 0.5)


def grapes():
    s = (0.42, 0.46); a = take("main", 173, [(140, 350), (383, 344), (428, 553), (210, 624)], s, "#b8aca2", 0.03, 0.9); h, w = a.shape[:2]; lum = a.mean(2); paper = np.array([0.925, 0.915, 0.89], np.float32)
    M = np.zeros((h, w), np.float32); cv2.ellipse(M, (int(.43 * w), int(.50 * h)), (int(.35 * w), int(.41 * h)), 0, 0, 360, 1, -1); M = cv2.GaussianBlur(M, (0, 0), .035 * w); ink = np.clip((0.86 - lum) / 0.22, 0, 1); ink = cv2.GaussianBlur(ink, (0, 0), 2)
    write("study-grapes", mix(np.broadcast_to(paper, a.shape).copy(), a, np.clip(M * ink * 1.15, 0, 1)) + noise(np.random.default_rng(2), h, w, 1.5)[..., None] * 0.006, s, OWN)


# ---------------------------------------------------------------- stand-ins

def daub(a, rng, n, where, size, colors, turn=(-90, 90), flat=0.55, spread=0.05):
    """Short strokes of a palette knife."""
    h, w = a.shape[:2]
    for _ in range(n):
        x, y = where(rng); c = rgb(colors[rng.integers(len(colors))]) + rng.normal(0, spread); r = size * rng.uniform(.5, 1.4) * w; cv2.ellipse(a, (int(x * w * 8), int(y * h * 8)), (int(r * 8), int(r * flat * rng.uniform(.5, 1.1) * 8)), float(rng.uniform(*turn)), 0, 360, [float(np.clip(q, 0, 1)) for q in c], -1, cv2.LINE_AA, 3)


def birch():
    s = (0.51, 0.76); rng = np.random.default_rng(5); w, h = round(s[0] * PPM), round(s[1] * PPM); y = np.linspace(0, 1, h)[:, None] * np.ones((1, w)); a = mix(np.broadcast_to(rgb("#aebcc2"), (h, w, 3)).copy(), rgb("#d9d8cf"), np.clip(y * 1.5, 0, 1).astype(np.float32)).astype(np.float32)
    a += (noise(rng, h, w, 40, 14) * .03)[..., None]; a = np.ascontiguousarray(np.clip(a, 0, 1)); daub(a, rng, 900, lambda r: (r.random(), r.uniform(.2, .8)), .018, ["#b9c4c6", "#d8d6cc", "#9fb0b8", "#e4e0d6"], (60, 120), .35)
    trunks = sorted([(rng.uniform(.0, 1), rng.uniform(.008, .032)) for _ in range(19)], key=lambda t: t[1])
    for x, r in trunks:
        lean = rng.uniform(-.03, .03); foot = .74 + 5.2 * r + rng.uniform(-.01, .01); k = .82 + 4 * r
        for j in range(int(foot * h)): t = j / h; cx = (x + lean * (1 - t) + .004 * np.sin(t * 9 + x * 40)) * w; q = r * w * (.62 + .5 * t); x0, x1 = int(max(0, cx - q)), int(min(w, cx + q)); u = (np.arange(x0, x1) - cx) / q; a[j, x0:x1] = np.clip(k * (.97 - .30 * np.clip(u, 0, 1) ** 1.5 - .07 * (u < -.8)), 0, 1)[:, None] * rgb("#f0ede4")
        for _ in range(int(16 + r * 700)): yy = rng.uniform(.02, foot - .02); cx = (x + lean * (1 - yy)) * w; q = r * w; side = rng.choice([-1, 1]); cv2.ellipse(a, (int(cx + side * q * .55), int(yy * h)), (int(q * rng.uniform(.25, .7)) + 1, int(1 + q * rng.uniform(.05, .22))), float(rng.uniform(-14, 14)), 0, 360, [float(v) for v in rgb("#2f2b2a") * rng.uniform(.7, 1.8)], -1, cv2.LINE_AA)
    daub(a, rng, 2600, lambda r: (r.random(), .42 * r.random() ** 1.25), .013, ["#8e2219", "#a83022", "#c24a30", "#6d1a18", "#b8604a", "#d8a08c"]); daub(a, rng, 420, lambda r: (r.random(), r.uniform(.3, .62)), .010, ["#a83022", "#c4553a", "#8e2219"])
    daub(a, rng, 1700, lambda r: (r.random(), 1 - .24 * r.random() ** 1.1), .017, ["#c99a3a", "#dcb45a", "#a8772a", "#e3c987", "#8a6a34", "#b5542e"], (-25, 25), .4); write("hall-birch", a + noise(rng, h, w, 1.2)[..., None] * .012, s, MINE)


def land(rng, w, h, sky, ground, ridges=5, base=.45, trees=True, sun=None, water=None):
    """Hills behind hills in the mist, a line of trees in front."""
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None] * np.ones((1, w), np.float32); a = mix(np.broadcast_to(rgb(sky[0]), (h, w, 3)).copy(), rgb(sky[1]), np.clip(y / base, 0, 1)); cl = np.clip(noise(rng, h, w, h * .035, h * .16) * .5 + .1, 0, 1) * np.clip(1 - y / base, 0, 1); a = mix(a, rgb(sky[2]), cl * .8)
    if sun: d = np.hypot((np.arange(w) / w - sun[0])[None] * w / h, y - sun[1]); a = mix(a, rgb(sky[2]), np.exp(-(d / .16) ** 2) * .9)
    for i in range(ridges):
        t = i / max(ridges - 1, 1); l = ndimage.gaussian_filter1d(rng.normal(0, 1, w), w * (.075 - .05 * t), mode="wrap"); l = l / l.std() * .030 * (1 + t); fine = ndimage.gaussian_filter1d(rng.normal(0, 1, w), 1.6, mode="wrap") * .008 * (0.3 + t) if trees else 0; line = base + (1 - base) * .62 * t ** 1.4 + l + fine
        m = np.clip((y - line[None]) * h / 1.5, 0, 1); c = rgb(ground[0]) * (1 - t) + rgb(ground[1]) * t; tex = noise(rng, h, w, 2.5, 5) * .035 * t + noise(rng, h, w, 14, 40) * .03; c = np.broadcast_to(c, a.shape) * (1 + tex[..., None] * 3); fog = np.exp(-np.clip(y - line[None], 0, 1) / .09)[..., None] * .22 * (1 - t); a = mix(a, c * (1 - fog) + rgb(sky[1]) * fog, m)
    if water: q = int(water * h); n = h - q; r = a[max(q - n, 0):q][::-1]; r = cv2.resize(r, (w, n)); r = np.stack([ndimage.gaussian_filter(r[..., k], (3, 7)) for k in range(3)], -1); a[q:] = r * .86 + rgb(ground[1]) * .06 + (noise(rng, n, w, 1.2, 22) * .012)[..., None]
    return np.clip(a + noise(rng, h, w, .8)[..., None] * .008, 0, 1)


def firs(a, rng, places, color):
    h, w = a.shape[:2]
    for x, y, t in places:
        for k in range(26): u = k / 26; q = t * h * (.03 + .19 * u) * rng.uniform(.75, 1.15); yy = y * h - t * h * (1 - u); cv2.fillPoly(a, [np.int32([[x * w - q, yy + t * h * .055], [x * w, yy - t * h * .02], [x * w + q, yy + t * h * .055], [x * w, yy + t * h * .03]])], [float(v) for v in rgb(color) * rng.uniform(.8, 1.2)], cv2.LINE_AA)
    return a


def ridge_sepia():
    s = (0.60, 0.64); rng = np.random.default_rng(12); w, h = round(s[0] * 1100), round(s[1] * 1100); a = np.ascontiguousarray(land(rng, w, h, ("#a8937c", "#d9cbb6", "#efe6d6"), ("#a8927a", "#3a2c20"), 6, .36, sun=(.64, .26)).astype(np.float32)); a = firs(a, rng, [(x, .99 + .02 * (i % 2), t) for i, (x, t) in enumerate(((.04, .52), (.12, .40), (.20, .30), (.86, .36), (.95, .56), (.78, .24)))], "#261c14"); g = a.mean(2, keepdims=True); write("study-ridge", g * np.array([1.08, .97, .82], np.float32), s, MINE)


def trio():
    for i, (sky, ground, seed, water) in enumerate(((("#6f9cc0", "#cfe0e6", "#f3f4ef"), ("#8aa6a6", "#2f4a2c"), 21, .68), (("#8d86b0", "#f0c9a4", "#fbe6c6"), ("#8f7f98", "#2c2836"), 22, None), (("#8fb4c8", "#e4ead8", "#ffffff"), ("#9db08c", "#4b6a2c"), 23, None))):
        s = (0.18, 0.12); rng = np.random.default_rng(seed); write(f"study-trio-{i + 1}", land(rng, 540, 360, sky, ground, 5, .42, water=water, sun=(.4, .3)), s, MINE)


def bridge():
    s = (0.28, 0.19); rng = np.random.default_rng(31); w, h = 840, 570; a = np.ascontiguousarray(land(rng, w, h, ("#b9b9b7", "#e2e1dd", "#f4f3ef"), ("#8f8e8b", "#2c2b2a"), 5, .50, water=.80).astype(np.float32)); x = np.linspace(.04, .96, 400); arc = .60 - .32 * (1 - ((x - .5) / .46) ** 2); dark = [.13, .13, .125]
    P = lambda X, Y: np.int32(np.stack([X * w, Y * h], 1)); cv2.polylines(a, [P(x, arc)], False, dark, 5, cv2.LINE_AA); cv2.polylines(a, [P(x, arc + .035)], False, dark, 3, cv2.LINE_AA); cv2.rectangle(a, (0, int(.262 * h)), (w, int(.285 * h)), dark, -1)
    for i in range(0, 400, 14): cv2.line(a, tuple(int(v) for v in P(x[i:i + 1], arc[i:i + 1])[0]), (int(x[i] * w), int(.27 * h)), dark, 2, cv2.LINE_AA)
    write("study-bridge", np.repeat(a.mean(2, keepdims=True), 3, 2) * np.array([1.0, .985, .955], np.float32), s, MINE)


def nebula():
    s = (0.125, 0.165); rng = np.random.default_rng(41); w, h = 500, 660; n = [noise(rng, h, w, k) for k in (60, 25, 9)]; t = np.clip(.42 + .22 * n[0] + .12 * n[1] + .06 * n[2], 0, 1); a = mix(np.broadcast_to(rgb("#0d1430"), (h, w, 3)).copy(), rgb("#3a62a8"), t); a = mix(a, rgb("#c79ab4"), np.clip((t - .62) * 2.6, 0, 1)); a = np.ascontiguousarray(a.astype(np.float32))
    for _ in range(170): cv2.circle(a, (int(rng.random() * w), int(rng.random() * h)), int(rng.choice([1, 1, 1, 2])), [.92, .94, 1.0], -1, cv2.LINE_AA)
    write("study-nebula", a, s, MINE)


def lily():
    s = (0.165, 0.115); rng = np.random.default_rng(43); w, h = 660, 460; a = np.broadcast_to(rgb("#241614"), (h, w, 3)).copy(); a = np.ascontiguousarray((a * (1 + .35 * noise(rng, h, w, 45)[..., None]).clip(.4, 2)).astype(np.float32))
    for cx, cy, R, seed in ((.36, .52, .30, 1), (.66, .42, .24, 2)):
        for k in range(6):
            q = np.radians(k * 60 + seed * 17); t = np.linspace(0, 1, 40); wd = .32 * np.sin(np.pi * t ** .8) * R * h; X, Y = cx * w + np.cos(q) * t * R * h * 1.35, cy * h + np.sin(q) * t * R * h * 1.35; nx, ny = -np.sin(q), np.cos(q)
            for f, c in ((1, "#b5431f"), (.72, "#d8662a"), (.38, "#eb9a4a")): cv2.fillPoly(a, [np.int32(np.concatenate([np.stack([X + nx * wd * f, Y + ny * wd * f], 1), np.stack([X - nx * wd * f, Y - ny * wd * f], 1)[::-1]]))], [float(v) for v in rgb(c)], cv2.LINE_AA)
    write("study-lily", cv2.GaussianBlur(a, (0, 0), 1.2), s, MINE)


def boats():
    s = (0.40, 0.56); rng = np.random.default_rng(47); w, h = round(s[0] * 1300), round(s[1] * 1300); n = noise(rng, h, w, 5, 60) * .5 + noise(rng, h, w, 20, 90) * .5; a = mix(np.broadcast_to(rgb("#16282c"), (h, w, 3)).copy(), rgb("#3e5a54"), np.clip(.4 + .25 * n, 0, 1)); a = np.ascontiguousarray(a.astype(np.float32))
    for cx, cy, L, ang, hull, inside in ((.34, .20, .62, -24, "#b98a3c", "#6a4622"), (.62, .47, .70, -24, "#8c3c22", "#3c2418"), (.40, .76, .66, -24, "#c9a562", "#5a4024")):
        t = np.linspace(-1, 1, 60); b = .17 * (1 - np.abs(t) ** 2.4); q = np.radians(ang); R = np.array([[np.cos(q), -np.sin(q)], [np.sin(q), np.cos(q)]])
        def shape(k, dy=0): p = np.concatenate([np.stack([t, -b * k], 1), np.stack([t, b * k], 1)[::-1]]) * L * w / 2; return np.int32(p @ R.T + [cx * w, cy * h + dy])
        cv2.fillPoly(a, [shape(1.05, 26)], [.03, .05, .06], cv2.LINE_AA); cv2.fillPoly(a, [shape(1.0, 8)], [float(v) for v in rgb(hull) * .55], cv2.LINE_AA); cv2.fillPoly(a, [shape(1.0)], [float(v) for v in rgb(hull)], cv2.LINE_AA); cv2.fillPoly(a, [shape(.80)], [float(v) for v in rgb(inside)], cv2.LINE_AA)
        for u in (-.45, 0, .42): p0, p1 = (np.array([[u, -.13], [u, .13]]) * L * w / 2) @ R.T + [cx * w, cy * h]; cv2.line(a, tuple(int(v) for v in p0), tuple(int(v) for v in p1), [float(v) for v in rgb(hull) * .9], 9, cv2.LINE_AA)
    a *= (1 + .05 * noise(rng, h, w, 2, 9))[..., None]; daub(a, rng, 240, lambda r: (r.random(), r.random()), .02, ["#28423f", "#a06a2c", "#54706a", "#1b3034"], (-34, -14), .16); write("study-boats", a, s, MINE)


def chapel():
    """An ink drawing of a small stone chapel, for the frame on the basement stairs."""
    s = (0.18, 0.14); rng = np.random.default_rng(53); w, h = 720, 560; a = np.full((h, w), .87, np.float32); L = lambda p, q, k=2, c=.16: cv2.line(a, tuple(int(v) for v in p), tuple(int(v) for v in q), c, k, cv2.LINE_AA)
    a[:330] += (noise(rng, 330, w, 14, 60) * .03)
    for x, r in ((90, 90), (625, 110), (560, 70)):
        for _ in range(900): q, d = rng.uniform(0, 6.28), r * np.sqrt(rng.random()); px, py = x + d * np.cos(q), 300 + .9 * d * np.sin(q); L((px, py), (px + rng.uniform(-7, 7), py + rng.uniform(-5, 5)), 1, float(rng.uniform(.2, .55)))
        L((x, 300), (x, 420), 7)
    for poly, c in (([(250, 420), (250, 270), (360, 190), (500, 270), (500, 420)], .66), ([(190, 420), (190, 170), (270, 170), (270, 420)], .56), ([(182, 172), (230, 60), (278, 172)], .30), ([(270, 272), (262, 262), (372, 176), (512, 262), (504, 274), (372, 190)], .28)): cv2.fillPoly(a, [np.int32(poly)], c, cv2.LINE_AA); cv2.polylines(a, [np.int32(poly)], True, .14, 2, cv2.LINE_AA)
    for y in range(180, 420, 13):
        for x in range(192 + (y // 13 % 2) * 12, 500, 25):
            if a[min(y, h - 1), x] > .5 and (x < 270 or y > 280): L((x, y), (x + 20, y), 1, .42); L((x, y), (x, y + 12), 1, .46)
    for x, y, k in ((310, 330, 1), (385, 330, 1), (455, 330, 1), (230, 230, .8), (372, 245, .7)): q = int(13 * k); cv2.rectangle(a, (x - q, y), (x + q, y + int(48 * k)), .14, -1); cv2.ellipse(a, (x, y), (q, int(20 * k)), 0, 180, 360, .14, -1, cv2.LINE_AA)
    for _ in range(1500): x, y = rng.uniform(0, w), 420 + 130 * rng.random() ** .8; L((x, y), (x + rng.uniform(4, 18), y + rng.uniform(-1, 1)), 1, float(rng.uniform(.4, .75)))
    write("hall-chapel", np.clip(a, 0, 1)[..., None] * np.array([1.0, .955, .86], np.float32), s, MINE)


ALL = {f.__name__.replace("_", "-"): f for f in (red_tree, winter_path, lake_tree, daisy, waterfall, forest, grapes, birch, ridge_sepia, trio, bridge, nebula, lily, boats, chapel)}
for n in sys.argv[1:] or ALL: ALL[n]()
