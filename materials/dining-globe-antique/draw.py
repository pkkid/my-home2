"""Draws the antique globe: ivory oceans, land in faded ochre, rose, and moss, brown graticule. Continent and ocean names only. u is longitude -180 to 180, v latitude -90 to 90.
Land outlines: Natural Earth 1:110m land, public domain. uv run -q --with numpy --with scipy --with pillow materials/dining-globe-antique/draw.py"""
import json, math, pathlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter
HERE = pathlib.Path(__file__).parent; W, H = 2048, 1024; S = 3
xy = lambda lon, lat: ((lon + 180) / 360 * W * S, (90 - lat) / 180 * H * S)
land = Image.new("L", (W * S, H * S)); d = ImageDraw.Draw(land)
for f in json.loads((HERE.parent / "globe-map-dark/ne_110m_land.json").read_text())["features"]:
    g = f["geometry"]
    for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
        for k, ring in enumerate(poly): d.polygon([xy(*p[:2]) for p in ring], fill=0 if k else 255)
grid = Image.new("L", (W * S, H * S)); d = ImageDraw.Draw(grid)
for lat in range(-75, 90, 15): d.line([xy(-180, lat), xy(180, lat)], fill=255 if lat == 0 else 150, width=4 if lat == 0 else 2)
for lon in range(-180, 181, 15): d.line([xy(lon, -75), xy(lon, 75)], fill=150, width=2)
for lat in (23.44, -23.44):
    for lon in range(-180, 180, 4): d.line([xy(lon, lat), xy(lon + 2, lat)], fill=140, width=2)
small = lambda im: np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255
def rose(cx, cy, r):                                          # compass rose, letters left out
    im = Image.new("L", (W * S, H * S)); d = ImageDraw.Draw(im); X, Y = xy(cx, cy); R = r / 360 * W * S; sx = 1 / math.cos(math.radians(cy))
    pt = lambda a, q: (X + sx * q * R * math.sin(a), Y - q * R * math.cos(a))
    for q, w in ((1, 5), (.93, 2), (.55, 2)): d.line([pt(i * math.pi / 60, q) for i in range(121)], fill=230, width=w)
    for i in range(72): d.line([pt(i * math.pi / 36, .93), pt(i * math.pi / 36, 1)], fill=200, width=2)
    for i in range(8):
        a = i * math.pi / 4; L = .88 if i % 2 == 0 else .55
        d.polygon([pt(a, L), pt(a + .22, .2), (X, Y)], fill=235); d.polygon([pt(a, L), pt(a - .22, .2), (X, Y)], fill=120)
    return small(im)
def plaque(cx, cy, w, h):                                     # pale label with a double frame and a small range of hills, no words
    face, ink = (Image.new("L", (W * S, H * S)) for _ in range(2)); X, Y = xy(cx, cy); a, b = w / 720 * W * S, h / 360 * H * S; d = ImageDraw.Draw(face); e = ImageDraw.Draw(ink)
    d.rounded_rectangle([X - a, Y - b, X + a, Y + b], radius=a * .12, fill=255)
    for q, t in ((.93, 6), (.84, 2)): e.rounded_rectangle([X - a * q, Y - b * q, X + a * q, Y + b * q], radius=a * .1, outline=255, width=t)
    for i, (x, y) in enumerate(((-.45, .30), (.05, .52), (.48, .24))): e.line([(X + (x - .3) * a, Y + .38 * b), (X + x * a, Y + (.38 - y) * b), (X + (x + .3) * a, Y + .38 * b)], fill=255, width=5)
    for q in (.50, .60): e.line([(X - .6 * a, Y + q * b), (X + .6 * a, Y + q * b)], fill=200, width=3)
    return small(face), small(ink)
def disc(cx, cy, r):
    im = Image.new("L", (W * S, H * S)); X, Y = xy(cx, cy); q = r / 360 * W * S; sx = 1 / math.cos(math.radians(cy)); ImageDraw.Draw(im).ellipse([X - q * sx, Y - q, X + q * sx, Y + q], fill=255); return small(im)
def cloud(s, seed):
    a = gaussian_filter(np.random.default_rng(seed).standard_normal((H, W)), s, mode=("nearest", "wrap")); return a / (3 * a.std())
L, G = small(land), small(grid); inside = distance_transform_edt(L > .5); shore = distance_transform_edt(L < .5)
pink, tan, brown = np.array([198, 142, 104.]), np.array([208, 178, 118.]), np.array([146, 104, 70.])
mix = np.clip(.5 + 1.1 * cloud(60, 1) + .3 * cloud(14, 2), 0, 1)[..., None]; hills = np.clip(.75 * cloud(6, 3) + .5 * cloud(2, 4) + .22, 0, 1)[..., None]
earth = (pink * mix + tan * (1 - mix)) * (1 - .75 * hills) + brown * .75 * hills
lon, lat = np.meshgrid(np.linspace(-180, 180, W), np.linspace(90, -90, H)); soft = lambda m: gaussian_filter(m.astype(float), 3)[..., None]
south, north = soft((lon > -84) & (lon < -30) & (lat < 12.6) & (lat > -57) & ~((lon < -77.5) & (lat > 7.2))), soft((lat > 7.2) & (lon < -12) & ~((lon > -77.5) & (lat < 12.6)))
rose_land = np.array([204, 150, 118.]) * (1 - .16 * hills) + 5 * cloud(9, 8)[..., None]; smoke = np.array([186, 176, 122.]) * (1 - .55 * hills) + np.array([140, 116, 78.]) * .55 * hills   # South America clean rose, North America smoky
earth = earth * (1 - south - north) + rose_land * south + smoke * north
earth = earth * (0.78 + 0.22 * np.clip(inside / 5, 0, 1))[..., None]
sea = np.array([222, 204, 164.]) - np.array([64, 70, 74.]) * np.exp(-shore / 5)[..., None] + 3 * cloud(30, 5)[..., None]
img = sea * (1 - L[..., None]) + earth * L[..., None]
line = np.array([140, 112, 78.]); img = img * (1 - .6 * G[..., None] * (1 - .5 * L[..., None])) + line * .6 * G[..., None] * (1 - .5 * L[..., None])
def words(items):                                             # small capitals, spread out, curved with the latitude
    im = Image.new("L", (W * S, H * S)); font = lambda q: ImageFont.truetype(FONT, q * S)
    for text, lon0, lat0, size, gap in items:
        f, sx = font(size), 1 / math.cos(math.radians(lat0)); X, Y = xy(lon0, lat0); step = [(f.getlength(c) + gap * S) * sx for c in text]; x = X - sum(step) / 2
        for c, w in zip(text, step):
            g = Image.new("L", (size * S * 2, size * S * 2)); ImageDraw.Draw(g).text((0, 0), c, font=f, fill=255); g = g.resize((int(g.width * sx), g.height), Image.LANCZOS); im.paste(255, (int(x), int(Y)), g); x += w
    return small(im)
FONT = next(str(p) for d in ("/usr/share/fonts",) for n in ("LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf", "NotoSerif-Bold.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf", "*Bold.ttf") for p in sorted(pathlib.Path(d).rglob(n)))
on_sea = words([("NORTH", -40, 38, 11, 9), ("ATLANTIC", -40, 32, 11, 9), ("OCEAN", -40, 26, 11, 9), ("SOUTH", -16, -8, 11, 9), ("ATLANTIC", -14, -16, 11, 9), ("OCEAN", -12, -24, 11, 9), ("SOUTH", -112, -32, 11, 9), ("PACIFIC", -110, -39, 11, 9), ("OCEAN", -108, -46, 11, 9), ("NORTH PACIFIC OCEAN", -155, 26, 11, 9), ("INDIAN OCEAN", 78, -22, 11, 9)])
on_land = words([("SOUTH", -60, -4, 12, 6), ("AMERICA", -57, -11, 12, 6), ("NORTH", -102, 50, 12, 8), ("AMERICA", -100, 43, 12, 8), ("AFRICA", 20, 12, 13, 12), ("EUROPE", 22, 53, 10, 6), ("ASIA", 90, 50, 14, 16), ("AUSTRALIA", 134, -24, 10, 5)])
img = img * (1 - .8 * on_sea[..., None]) + np.array([92, 68, 46.]) * .8 * on_sea[..., None]; img = img * (1 - .85 * on_land[..., None]) + np.array([44, 28, 36.]) * .85 * on_land[..., None]
pale, dark = np.array([232, 218, 184.]), np.array([62, 50, 50.]); D, R = disc(-29, -42, 9), rose(-29, -42, 8.4); F, K = plaque(-127, -12, 17, 21)
for cover, ink in ((D, R), (F, K)): cover, ink = cover[..., None], .85 * ink[..., None]; img = img * (1 - cover) + (pale * (1 - ink) + dark * ink) * cover
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(HERE / "color.jpg", quality=94)
