"""Draws glazes and small surfaces for the dining room and the breakfast nook: blue and white porcelain with a lotus scroll (repeats around a bowl), a mosaic of
small white shards, plain glazes in orange, lime, blush, and sage green, a pot with a blue band, bark cork, and a misty mountain lake for a picture frame.

    uv run -q --with pillow --with numpy --with scipy materials/porcelain-lotus-blue/make.py"""
import json, pathlib, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
M = pathlib.Path(__file__).resolve().parents[1]
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055)
mixc = lambda a, b, k: a + (b - a) * np.clip(k, 0, 1)[..., None]; pic = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def noisy(r, shape, s, mode="wrap"): n = gaussian_filter(r.normal(size=shape), s, mode=mode); return n / n.std()


def save(name, color, rough=None, height=None, px=None, **spec):
    d = M / name; d.mkdir(exist_ok=True); files = {}
    if color is not None: pic(srgb(color)).save(d / "color.jpg", quality=93); files["color"] = "color.jpg"
    if rough is not None: pic(rough).save(d / "roughness.jpg", quality=88); files["roughness"] = "roughness.jpg"
    if height is not None: gy, gx = np.gradient(height); n = np.dstack([-gx * px, gy * px, np.ones_like(height)]); n /= np.linalg.norm(n, axis=2, keepdims=True); pic(n * .5 + .5).save(d / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    (d / "material.json").write_text(json.dumps({"id": name, "source": "drawn by materials/porcelain-lotus-blue/make.py", "license": "made for this project", "color": "#ffffff", **spec, **({"files": files} if files else {})}, indent=2) + "\n")


# ---------------------------------------------------------------- porcelain: one quarter of the way around a bowl (127 mm) by 150 mm up its side
W, H = 1270, 1500; k = 2; im = Image.new("L", (W * k * 3, H * k), 0); d = ImageDraw.Draw(im); P = lambda x, y: ((x + W) * k, (H - y) * k)


def stroke(pts, w0, w1, tone=255):
    """A brush line that swells and thins."""
    pts = [np.array(p, float) for p in pts]; n = 140
    for i in range(n + 1):
        t = i / n; q = pts
        while len(q) > 1: q = [a + (b - a) * t for a, b in zip(q, q[1:])]
        w = (w0 + (w1 - w0) * t) * (.75 + .5 * np.sin(np.pi * t)); x, y = q[0]
        for o in (-W, 0, W): a, b = P(x + o, y); d.ellipse([a - w * k, b - w * k, a + w * k, b + w * k], fill=tone)


def petal(cx, cy, ang, L, B, fill, line=255):
    t = np.linspace(0, 1, 24); w = B * np.sin(np.pi * t ** .75) ** .8; ca, sa = np.cos(ang), np.sin(ang); a = [(cx + ca * L * s - sa * q, cy + sa * L * s + ca * q) for s, q in zip(t, w)]; b = [(cx + ca * L * s + sa * q, cy + sa * L * s - ca * q) for s, q in zip(t, w)][::-1]
    for o in (-W, 0, W): d.polygon([P(x + o, y) for x, y in a + b], fill=fill); d.line([P(x + o, y) for x, y in a + b + a[:1]], fill=line, width=6 * k)


def lotus(cx, cy, s):
    for a, L in ((8, 150), (172, 150), (32, 165), (148, 165), (58, 175), (122, 175), (90, 185)): petal(cx, cy, np.radians(a), L * s, 34 * s, 95)
    for a, L in ((45, 95), (135, 95), (90, 105)): petal(cx, cy, np.radians(a), L * s, 22 * s, 190)


mid = 640
for x0, up in ((0, 1), (W / 2, -1)):
    stroke([(x0, mid - 30 * up), (x0 + 160, mid + 230 * up), (x0 + W / 2 - 160, mid + 230 * up), (x0 + W / 2, mid + 30 * up)], 10, 10)
    for q, side in ((.22, 1), (.42, -1), (.62, 1), (.80, -1)):
        x = x0 + W / 2 * q; y = mid + up * (165 * np.sin(np.pi * q) - 10); stroke([(x, y), (x + 40, y + side * up * 70), (x + 105, y + side * up * 85), (x + 95, y + side * up * 30), (x + 62, y + side * up * 42)], 9, 5)
        petal(x + 10, y + side * up * 8, np.radians(90 * side * up + 35), 88, 20, 150)
for i in range(26):                                            # small tendrils and leaves fill the ground between the flowers
    q = np.random.default_rng(100 + i); x = W * ((i * .381966) % 1); y = 385 + 700 * ((i + .5) / 26); a = q.uniform(0, 6.28); c, s = np.cos(a), np.sin(a); L = q.uniform(55, 85); stroke([(x, y), (x + c * L, y + s * L), (x + c * L - s * L * .9, y + s * L + c * L * .9), (x - s * L * .5, y + c * L * .5)], 7, 4, 215); petal(x + c * L * .6, y + s * L * .6, a - .7, 62, 15, 150, 225); petal(x + c * 8, y + s * 8, a + 2.2, 52, 13, 130, 225)
for x0, y0 in ((W * .25, mid - 60), (W * .75, mid - 105), (W * .02, mid + 300), (W * .55, mid + 330)):      # clear ground behind the flowers
    for o in (-W, 0, W): a, b = P(x0 + o, y0 + 75); d.ellipse([a - 150 * k, b - 115 * k, a + 150 * k, b + 115 * k], fill=0)
lotus(W * .25, mid - 60, 1.0); lotus(W * .75, mid - 105, 1.0); lotus(W * .02, mid + 300, .78); lotus(W * .55, mid + 330, .78)
for y, w in ((1120, 9), (1150, 4), (1330, 9), (330, 9), (300, 4), (110, 14)): [d.line([P(-W, y), P(2 * W, y)], fill=255, width=2 * w * k)]
for i in range(-12, 24):                                       # a key band under the rim, and petals around the foot
    x = i * W / 12; s = W / 12
    for a, b in (((8, 1180), (8, 1300)), ((8, 1300), (86, 1300)), ((86, 1300), (86, 1210)), ((86, 1210), (38, 1210)), ((38, 1210), (38, 1265)), ((38, 1265), (62, 1265)), ((8, 1180), (s + 8, 1180))): d.line([P(x + a[0], a[1]), P(x + b[0], b[1])], fill=235, width=11 * k)
    petal(x + s / 2, 125, np.pi / 2, 165, 40, 80)
ink = np.asarray(im.crop((W * k, 0, 2 * W * k, H * k)).resize((W, H), Image.LANCZOS), float) / 255; r = np.random.default_rng(3); pool = noisy(r, (H, W), 14); soft = gaussian_filter(ink, 1.6, mode="wrap"); halo = gaussian_filter(ink, 9, mode="wrap")
c = mixc(np.broadcast_to(lin("#e3e6e6"), (H, W, 3)), lin("#8fa6cc"), .32 * halo); c = mixc(c, lin("#2b4a92"), np.clip(soft * (1 + .12 * pool), 0, 1) ** 1.1); c = mixc(c, lin("#182c63"), step(.72, 1.05, soft + .10 * pool) * .7)
save("porcelain-lotus-blue", c, about="Blue and white porcelain with a lotus scroll. The picture repeats four times around a bowl", size_m=[.127, .150], roughness=.14)

# ---------------------------------------------------------------- shards of white glass in light grout
N = 1024; r = np.random.default_rng(8); p = r.uniform(0, 1, (330, 2))
for _ in range(3):                                             # even the pieces out a little
    q = np.concatenate([p + (a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]); g = np.stack(np.meshgrid(np.linspace(0, 1, 260, False), np.linspace(0, 1, 260, False)), -1).reshape(-1, 2); i = cKDTree(q).query(g)[1]; m = np.zeros((len(q), 2)); np.add.at(m, i, g); cnt = np.bincount(i, minlength=len(q)); s = slice(4 * 330, 5 * 330); p = np.where(cnt[s, None] > 0, (m[s] / np.maximum(cnt[s, None], 1) - 0), p) % 1
q = np.concatenate([p + (a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]); g = np.stack(np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N), -1); D, I = cKDTree(q).query(g.reshape(-1, 2), k=2); a, b = q[I[:, 0]], q[I[:, 1]]; edge = (((D[:, 1] ** 2 - D[:, 0] ** 2) / (2 * np.linalg.norm(a - b, axis=1)))).reshape(N, N); cell = (I[:, 0] % 330).reshape(N, N)
tone = r.normal(size=330)[cell]; shard = step(.0025, .0055, edge); tilt = r.normal(size=(330, 2))[cell]; col = mixc(np.broadcast_to(lin("#e4e3df"), (N, N, 3)), lin("#c9cbd0"), step(.4, 1.6, tone)); col = mixc(col, lin("#f0efeb"), step(.4, 1.5, -tone)); c = mixc(np.broadcast_to(lin("#a9a59d"), (N, N, 3)), col, shard)
save("mosaic-shards-white", c, np.clip(.62 - .50 * shard + .02 * tone, 0, 1), shard * 3 + shard * (tilt[..., 0] * g[..., 0] + tilt[..., 1] * g[..., 1]) * 22, .5, about="Broken white glass and mirror in light grout", size_m=[.090, .090], roughness_range=[.10, .70], normal_strength=.7)

# ---------------------------------------------------------------- plain glazes
for name, col, ro, amp in (("ceramic-orange", "#e0661a", .24, .035), ("ceramic-lime", "#9fb266", .28, .04), ("ceramic-blush", "#d8c3b5", .55, .035), ("glaze-sage-green", "#707e74", .20, .10), ("ceramic-cream-tall", "#d9d2c2", .36, .03)):
    r = np.random.default_rng(len(name) + ord(name[-1])); f = noisy(r, (512, 512), 30); g = noisy(r, (512, 512), 3); speck = step(2.6, 3.4, noisy(r, (512, 512), 1.6)); c = lin(col) * np.exp(amp * f + .3 * amp * g)[..., None]; c = mixc(c, lin(col) * .45, speck * (.5 if name == "glaze-sage-green" else .15)); save(name, c, np.clip(ro + .03 * f + .012 * g, 0, 1), about="Glazed earthenware", size_m=[.12, .12], roughness_range=[ro - .06, ro + .06])
N = 512; r = np.random.default_rng(12); f = noisy(r, (N, N), 9) + .7 * noisy(r, (N, N), (3, 8)); pore = step(1.5, 2.1, noisy(r, (N, N), (2, 5))); c = lin("#a97850") * np.exp(.10 * f)[..., None]; c = mixc(c, lin("#4b2d18"), pore * .8); save("cork-natural", c, None, f - 3 * pore, .25, about="Cork stopper", size_m=[.05, .05], roughness=.88, normal_strength=.6)
N = 512; r = np.random.default_rng(21); yy, xx = np.mgrid[0:N, 0:N] / N; ply = np.abs(((xx * 6 + yy * 6) % 1) - .5) * 2; f = noisy(r, (N, N), (1.2, 5)); c = lin("#a38b66") * np.exp(.16 * f)[..., None]; c = mixc(c, lin("#5d4327"), step(.35, .0, ply) * .75); save("rope-jute", c, None, 4 * np.sqrt(np.clip(ply, 0, 1)) + .4 * f, .30, about="Twisted jute twine", size_m=[.012, .012], roughness=.92, normal_strength=.8)
c = np.broadcast_to(lin("#cdb793"), (N, N, 3)) * np.exp(.03 * noisy(r, (N, N), 4))[..., None]; wob = .004 * noisy(r, (1, N), (0, 30)); k = step(.31, .325, yy + wob); c = mixc(np.broadcast_to(lin("#5f86a6"), (N, N, 3)) * np.exp(.09 * noisy(r, (N, N), (5, 16)))[..., None], c, k); save("ceramic-blue-band", c, None, None, None, about="Sand colored earthenware under a blue glazed rim. One picture is as high as the pot", size_m=[.085, .085], roughness=.45)

# ---------------------------------------------------------------- apple: red streaks from the stalk over yellow, with pale dots. The picture goes once around
W, H = 1536, 768; r = np.random.default_rng(31); yy, xx = np.mgrid[0:H, 0:W]; v = 1 - (yy + .5) / H; st = np.zeros((H, W))
for s, a in ((3, .8), (8, 1), (22, .9)): st += a * gaussian_filter(r.normal(size=(H, W)), (150, s), mode=("nearest", "wrap")) / gaussian_filter(r.normal(size=(H, W)), (150, s), mode=("nearest", "wrap")).std()
st /= st.std(); side = gaussian_filter(r.normal(size=(H, W)), (200, 190), mode=("nearest", "wrap")); side /= side.std(); f = gaussian_filter(r.normal(size=(H, W)), 3, mode=("nearest", "wrap")); f /= f.std(); red = np.clip(.72 + .13 * st + .20 * side + .03 * f, 0, 1) * step(.0, .18, v) * (1 - .45 * step(.93, 1, v))
c = mixc(np.broadcast_to(lin("#d9b04a"), (H, W, 3)), lin("#c4552c"), step(.15, .5, red)); c = mixc(c, lin("#a8241f"), step(.42, .82, red)); c = mixc(c, lin("#7c1418"), step(.80, 1.05, red) * .6); q = np.stack([r.uniform(0, W, 900), r.uniform(0, H, 900)], 1); D = cKDTree(q).query(np.stack([xx, yy], -1).reshape(-1, 2))[0].reshape(H, W); c = mixc(c, lin("#e0b98a"), step(2.6, 1.0, D) * .55); c = mixc(c, lin("#8a7440"), step(.955, 1, v + .008 * st) * .7)
save("apple-skin-gala", c, np.clip(.36 + .02 * f, 0, 1), about="Skin of a red and yellow apple", size_m=[.200, .085], roughness_range=[.32, .42])

# ---------------------------------------------------------------- a quiet picture: mountains in morning mist behind a lake, 180 x 130 mm
W, H = 1620, 1170; r = np.random.default_rng(41); x = np.arange(W) / W; yy, xx = np.mgrid[0:H, 0:W]; y = yy / H; X = xx / W; shore = .665


def ridge(seed, base, amp, rough, n=11):
    """A skyline as a sum of octaves with sharp crests."""
    q = np.random.default_rng(seed); z = np.zeros(W)
    for o in range(n): f = 1.3 * 2 ** o; k = np.interp(x * f + q.uniform(0, 50), np.arange(60 + int(f)), q.uniform(-1, 1, 60 + int(f))) if f < 700 else 0; z += (1 - 2 * np.abs(k)) * rough ** o if o < 5 else k * rough ** o
    return base - amp * (z - z.mean()) / (z.max() - z.min())


sky = mixc(np.broadcast_to(lin("#8fa9bf"), (H, W, 3)), lin("#efd9c0"), step(.0, .55, y)); cl = noisy(r, (H, W), (16, 150), "reflect") + .5 * noisy(r, (H, W), (7, 60), "reflect"); sky = mixc(sky, lin("#f6eadb"), step(.2, 2.2, cl) * .55 * step(.55, .1, y)); img = sky
for i, (base, amp, ro, col, mist) in enumerate(((.42, .30, .52, "#93a4b4", .80), (.50, .22, .54, "#6f8494", .62), (.565, .17, .56, "#4d6470", .45), (.625, .10, .60, "#35494c", .30))):
    line = ridge(60 + i * 7, base, amp, ro); below = step(-.0012, .0012, y - line[None, :]); depth = np.clip((y - line[None, :]) / .22, 0, 1); q = np.random.default_rng(90 + i); tex = noisy(q, (H, W), (3, 2), "reflect") + noisy(q, (H, W), (14, 7), "reflect"); c = lin(col) * np.exp((.05 + .035 * i) * tex)[..., None]; c = mixc(c, lin("#e6dccf"), mist * depth ** .8); img = mixc(img, c, below)
line = shore - .018 - .010 * np.abs(noisy(r, (1, W), (0, 60), "reflect")[0]); q = np.random.default_rng(5); xs = 0
trees = np.zeros((H, W)); 
while xs < W:                                                  # firs along the far shore, in groups
    h = H * q.uniform(.018, .060) * (1 + .5 * np.sin(xs / W * 9 + 1)); w = h * .19; b = line[min(xs, W - 1)] * H + 4; t = np.clip((yy - (b - h)) / h, 0, 1); s = w * (t ** .9) * (.72 + .28 * np.abs(((t * 9 + q.uniform()) % 1) - .5) * 2); x0, x1 = max(0, int(xs - w - 3)), min(W, int(xs + w + 3)); trees[:, x0:x1] = np.maximum(trees[:, x0:x1], (step(1.2, -1.2, np.abs(xx - xs) - s) * (yy > b - h) * (yy < b + 3))[:, x0:x1]); xs += int(q.uniform(3, 15) if q.uniform() < .93 else q.uniform(30, 90))
land = np.maximum(step(-.001, .001, y - line[None, :]), trees); img = mixc(img, lin("#1f2c28") * np.exp(.12 * noisy(r, (H, W), 3))[..., None], land * .93); fog = np.exp(-((y - shore + .03 + .008 * noisy(r, (H, W), (30, 120), "reflect")) / .030) ** 2); img = mixc(img, lin("#eadfd1"), .45 * fog)
rows = np.clip(((2 * shore - y) * H).astype(int), 0, H - 1); rip = noisy(r, (H, W), (1.4, 26), "reflect") + .6 * noisy(r, (H, W), (3, 70), "reflect"); near = np.clip((y - shore) / (1 - shore), 0, 1); src = np.clip(rows + (rip * (1 + 9 * near)).astype(int), 0, int(shore * H) - 1); mirror = gaussian_filter(img, (2.2, 1.2, 0))[src, xx]; water = mirror * (.80 - .22 * near)[..., None] * np.exp(.05 * rip * (.3 + near))[..., None]; img = np.where((y > shore)[..., None], water, img)
q = np.random.default_rng(17); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)      # reeds in the near corner
for i in range(150):
    a = q.beta(1.1, 2.6) * W * .42; h = H * q.uniform(.06, .22) * (1 - a / W * 1.5); b = H + 5; le = q.normal(.05, .13) * h; pts = [(a + le * t * t, b - h * t) for t in np.linspace(0, 1, 12)]; d.line(pts, fill=255, width=2 if q.uniform() < .7 else 3)
img = mixc(img, lin("#1c221a"), np.asarray(im.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(1.0)), float) / 255 * .92); vig = 1 - .22 * ((X - .5) ** 2 + (y - .5) ** 2) * 2; img = img * vig[..., None] * np.exp(.018 * r.normal(size=(H, W)))[..., None]
save("print-misty-lake", img, about="A misty mountain lake, drawn by code. For the picture frame in the dining room", size_m=[.180, .130], roughness=.30)
