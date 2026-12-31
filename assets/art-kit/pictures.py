"""Finishes the wall pictures: cuts them out of the stacked frames, takes the color of the room light out, removes what does not belong
(reflections, signatures, figures), and writes materials/art-<id>/.

  python assets/art-kit/pictures.py stack [name ...]    lays the video frames over each other, results in build/art/stack/
  python assets/art-kit/pictures.py [room or function]  finishes and writes the materials
Needs opencv-python-headless, numpy, scipy, pillow. The videos are private, so this runs only on the owner's computer.
"""
import json, pathlib, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import video as v
from shots import C

ROOT = pathlib.Path(__file__).resolve().parents[2]; CACHE = ROOT / "build/art/stack"; PPM = 1024
OWNER = ("the owner's wall art, cleaned up from several video frames, cropped to the picture", "owner's artwork, only for this walkthrough")


def rgb(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def stacked(name):
    z = np.load(CACHE / f"{name}.npz"); return z["a"].astype(np.float32), int(z["M"]), float(z["srcpx"])


def keep_stack(name):
    """Lays the video frames of one picture over each other and keeps the result."""
    c = dict(C[name]); c.pop("blur", None); print(name, flush=True); r, i = v.stack(c.pop("v"), c.pop("win"), c.pop("at"), c.pop("px"), c.pop("size"), **c); np.savez_compressed(CACHE / f"{name}.npz", a=np.clip(r, 0, 1).astype(np.float16), M=i["M"], srcpx=i["srcpx"], ref=i["ref"])


def light(a, M, box, paint, level=1.0):
    """Takes out the room light: `box` (meters from the corner of the marked rectangle) shows something whose real color is `paint`."""
    x0, y0, x1, y1 = (int(round(M + q * PPM)) for q in box); p = v.linear(v.to8(a[max(y0, 0):y1, max(x0, 0):x1])).reshape(-1, 3); m = np.median(p[p.sum(1) > 0.01], 0); g = v.linear(v.to8(rgb(paint)[None, None]))[0, 0] / m * level
    return v.encode(soft(v.linear(v.to8(np.clip(a, 0, 1))) * g)).astype(np.float32), g


def soft(x, knee=0.70, top=0.90):
    """Rolls off the brightest parts, because paper and paint never reflect everything."""
    y = np.maximum(x, 0); over = y > knee; y = np.where(over, knee + (top - knee) * (1 - np.exp(-(y - knee) / (top - knee))), y); return y


def tone(a, gamma=1.0, black=0.0, sat=1.0):
    x = np.clip((a - black) / (1 - black), 0, 1) ** gamma; g = x @ np.array([0.2126, 0.7152, 0.0722], np.float32); return np.clip(g[..., None] + (x - g[..., None]) * sat, 0, 1)


def cut(a, M, box=(0, 0, 0, 0), reach=0.02, inset=2.0, sides="tblr", size=None, show=True, bend=2):
    """Moves the marked rectangle inward by box (left, top, right, bottom, in meters), then follows the real edges and cuts."""
    l, t, r, b = (int(round(q * PPM)) for q in box); h, w = a.shape[:2]; x0, y0, x1, y1 = M + l, M + t, w - M - r, h - M - b; m = min(x0, y0, w - x1, h - y1); out = a[y0 - m:y1 + m, x0 - m:x1 + m]
    o = v.straighten(out, m, reach, inset, show, sides, bend); return cv2.resize(o, (round(size[0] * PPM), round(size[1] * PPM)), interpolation=cv2.INTER_AREA if size[0] * PPM < o.shape[1] else cv2.INTER_CUBIC) if size else o


def mask_of(shape, polys, grow=0):
    m = np.zeros(shape[:2], np.uint8)
    for p in polys: cv2.fillPoly(m, [np.round(np.array(p) * [shape[1], shape[0]]).astype(np.int32)], 255)
    return cv2.dilate(m, np.ones((3, 3)), iterations=grow) if grow else m


def heal(a, poly, shift, soft_edge=4, flip=False, blend=True):
    """Covers a place with another part of the same picture. poly and shift in fractions of the picture. With blend, brightness and color
    are taken over from the surroundings of the covered place."""
    h, w = a.shape[:2]; m = mask_of(a.shape, [poly]); dx, dy = shift[0] * w, shift[1] * h; src = cv2.warpAffine(a, np.float32([[1, 0, -dx], [0, 1, -dy]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    if flip: ys, xs = np.nonzero(m); x0, x1 = xs.min(), xs.max(); src = src.copy(); src[:, x0:x1 + 1] = src[:, x0:x1 + 1][:, ::-1]
    if blend:
        rim = cv2.dilate(m, np.ones((5, 5)), iterations=2) > 0; rim &= m == 0; d = np.where(rim[..., None], a - src, 0).astype(np.float32); n = rim.astype(np.float32); s = max(4.0, 0.35 * np.sqrt((m > 0).sum()))
        k = lambda x: cv2.GaussianBlur(x, (0, 0), s) + 0.02 * cv2.GaussianBlur(x, (0, 0), 3 * s); src = src + k(d) / (k(n) + 1e-6)[..., None]
    e = np.clip(cv2.GaussianBlur((m > 0).astype(np.float32), (0, 0), soft_edge) * 2 - 0.5, 0, 1)[..., None]; e = np.where((cv2.dilate(m, np.ones((3, 3)), iterations=int(soft_edge * 2)) > 0)[..., None], e, 0)
    return np.clip(a * (1 - e) + src * e, 0, 1).astype(np.float32)


def paint_out(a, poly, radius=6):
    """For small things on a calm ground: fills from the edges inward."""
    m = mask_of(a.shape, [poly]); f = cv2.inpaint(v.to8(a)[..., ::-1], m, radius, cv2.INPAINT_TELEA)[..., ::-1].astype(np.float32) / 255; e = cv2.GaussianBlur((m > 0).astype(np.float32), (0, 0), 1.2)[..., None]; f = cv2.GaussianBlur(f, (0, 0), 1.0); return a * (1 - e) + f * e


def ellipse(x, y, rx, ry, n=28): t = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.stack([x + rx * np.cos(t), y + ry * np.sin(t)], 1)
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def write(aid, a, size, source=OWNER, roughness=0.6, note=None, seed=1, extra=None):
    """The material. A trace of grain keeps smooth skies from showing steps."""
    a = np.clip(a, 0, 1); want = (round(size[0] * PPM), round(size[1] * PPM))
    if (a.shape[1], a.shape[0]) != want: a = cv2.resize(a.astype(np.float32), want, interpolation=cv2.INTER_AREA if a.shape[1] > want[0] else cv2.INTER_CUBIC)
    rng = np.random.default_rng(seed); a = np.clip(a, 0.015, 0.925) + rng.normal(0, 0.0035, a.shape[:2])[..., None]; d = ROOT / f"materials/art-{aid}"; d.mkdir(exist_ok=True)
    Image.fromarray(v.to8(a)).save(d / "color.jpg", quality=93, subsampling=0, optimize=True)
    m = {"id": f"art-{aid}", "color": "#ffffff", "roughness": roughness, "metallic": 0, "size_m": [round(s, 4) for s in size], "texels_per_m": PPM, "files": {"color": "color.jpg"}, "source": source[0], "license": source[1]}
    if note: m["note"] = note
    if extra: m.update(extra)
    (d / "material.json").write_text(json.dumps(m, indent=2) + "\n")


# ---------------------------------------------------------------- helpers for single pictures

def got(name, ref=None, box=(0, 0, 0, 0), blur=0.8, gain=None, level=1.0, size=None, **kw):
    """The usual way: room light out, sharpen, cut. gain replaces the measured light."""
    a, M, s = stacked(name)
    if gain is not None: a = v.encode(soft(v.linear(v.to8(np.clip(a, 0, 1))) * np.array(gain, np.float32) * level)).astype(np.float32)
    elif ref: a, _ = light(a, M, *ref, level=level)
    return cut(v.sharpen(np.clip(a, 0, 1), blur * s, 8), M, box, size=size, show=False, **kw)


def recolor(a, polys, cols, edge=9, dark=None):
    """Keeps the brightness but takes the color from the same rows between two columns: for colored reflections."""
    h, w = a.shape[:2]; m = cv2.GaussianBlur(mask_of(a.shape, polys).astype(np.float32) / 255, (0, 0), edge)[..., None]; L = np.array([.3, .5, .2], np.float32); c = np.median(a[:, int(cols[0] * w):int(cols[1] * w)], 1); c = cv2.GaussianBlur(c[:, None], (0, 0), sigmaX=1, sigmaY=6)[:, 0]; c = c / np.maximum(c @ L, .02)[:, None]
    g = (a @ L)[..., None]; new = g * c[:, None]
    if dark: q = np.clip((g - dark) / .12, 0, 1); new = new * q + g * (1 - q)
    return np.clip(a * (1 - m) + new * m, 0, 1)


def paper(a, color="#e6e4de", low=.62, sat=.13, reach=.03):
    """Evens out the light on white paper. Paper is what is bright and has no color; the light over the drawing is carried on from the paper around it."""
    h, w = a.shape[:2]; b = cv2.GaussianBlur(a, (0, 0), 1.2); hi, lo = b.max(2), b.min(2); near = cv2.dilate(cv2.GaussianBlur(hi, (0, 0), 3), np.ones((61, 61))); m = ((hi - lo < sat * hi) & (hi > low * near)).astype(np.uint8); m = cv2.erode(m, np.ones((5, 5))).astype(np.float32); total = np.zeros_like(a); weight = np.zeros((h, w), np.float32)
    for k, s in enumerate((reach * w, 3 * reach * w, 10 * reach * w)): g = .02 ** k; total += g * cv2.GaussianBlur(a * m[..., None], (0, 0), s); weight += g * cv2.GaussianBlur(m, (0, 0), s)
    r = a / np.maximum(total / np.maximum(weight, 1e-6)[..., None], .1); r = np.clip(r / .97, 0, 1); q = cv2.GaussianBlur(r, (0, 0), 1); t = np.clip((q.min(2) - .90) / .05, 0, 1) * np.clip((.10 - (q.max(2) - q.min(2))) / .05, 0, 1); r = r + (1 - r) * t[..., None]; return r * rgb(color)


def noise(shape, scale, seed, octaves=4):
    """Soft cloud-like noise, -1 to 1."""
    rng = np.random.default_rng(seed); out = np.zeros(shape, np.float32); amp = 1.0
    for _ in range(octaves):
        n = rng.normal(size=(max(2, int(shape[0] / scale) + 3), max(2, int(shape[1] / scale) + 3))).astype(np.float32); out += amp * cv2.resize(n, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC); amp *= 0.5; scale = max(1.0, scale / 2)
    return np.clip(out / 2.2, -1, 1)


def slide(k, box):
    """Part of one of the CC0 landscapes in media/tv-slides. box in fractions: left, top, right, bottom."""
    a = np.asarray(Image.open(ROOT / f"media/tv-slides/landscape-{k:02d}.jpg").convert("RGB")).astype(np.float32) / 255; h, w = a.shape[:2]; x0, y0, x1, y1 = box; return a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]


def fill(a, size):
    """Crops the middle to the shape of size."""
    h, w = a.shape[:2]; r = size[0] / size[1]
    if w / h > r: n = int(h * r); a = a[:, (w - n) // 2:(w - n) // 2 + n]
    else: n = int(w / r); a = a[(h - n) // 2:(h - n) // 2 + n]
    return cv2.resize(a, (round(size[0] * PPM), round(size[1] * PPM)), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- foyer

def foyer_lighthouse():
    a = got("lighthouse", ((.15, -.022, .65, -.008), "#e8e8e4"), level=0.95, inset=3); h, w = a.shape[:2]
    lin = v.linear(v.to8(a)); y0 = int(.62 * h); e = int(.104 * w); band = np.median(lin[y0:, e - 60:e - 18].reshape(-1, 3), 0) - np.median(lin[y0:, e + 14:e + 50].reshape(-1, 3), 0)     # a door reflected in the glass
    x = np.arange(w); veil = np.clip((e + 6 - x) / 14, 0, 1)[None, :, None] * np.clip((np.arange(h) - .36 * h) / (.12 * h), 0, 1)[:, None, None]; lin = np.maximum(lin - veil * np.maximum(band, 0), 0.004); a = v.encode(lin).astype(np.float32)
    a = heal(a, rect(-.01, .885, .10, 1.01), (.125, -.02), soft_edge=6)     # title and signature
    write("foyer-lighthouse", a, (.827, .227))


def foyer_shoreline():
    """The sky, colors, and wave lines are the owner's picture. The people are gone: sea and sand behind them are new, from a CC0 beach."""
    size = (.36, .275); a = got("shore", ((0, -.06, .3, -.04), "#d3c8b2"), level=0.86, blur=0.6, size=size); h, w = a.shape[:2]; X = np.linspace(-1, 1, w); fy = (np.arange(h) + .5) / h
    people = np.zeros((h, w), bool)
    for x0, x1 in ((.09, .23), (.33, .45), (.49, .71), (.71, .91)): people[int(.32 * h):, int(x0 * w):int(x1 * w)] = True
    people[int(.80 * h):] = False; smooth = np.empty_like(a); G = cv2.GaussianBlur(a, (0, 0), 2)
    for c in range(3):                                       # every row is a smooth curve through what shows between the people
        for y in range(h):
            ok = ~people[y]; k = 2 if fy[y] < .47 else 1; smooth[y, :, c] = np.polyval(np.polyfit(X[ok], G[y, ok, c], k), X)
    smooth = cv2.GaussianBlur(smooth, (0, 0), sigmaX=1, sigmaY=1.2)
    row = np.interp(np.arange(h), [0, .458 * h, .4695 * h, .4705 * h, .485 * h, h], [0, .450 * h, .455 * h, .490 * h, .495 * h, h - 1]).astype(np.float32); smooth = cv2.remap(smooth, np.meshgrid(np.arange(w, dtype=np.float32), row)[0], np.meshgrid(np.arange(w), row)[1].astype(np.float32), cv2.INTER_LINEAR)     # the horizon is a line again
    smooth *= 1 + np.clip((fy - .46) / .04, 0, 1)[:, None, None] * (np.array([1.01, .97, 1.07], np.float32) - 1)
    s = cv2.resize(slide(10, (.30, .487, 1, .90))[:, ::-1], (w, h - int(.468 * h)), interpolation=cv2.INTER_AREA); g = s @ np.array([.3, .5, .2], np.float32); fine = g - cv2.GaussianBlur(g, (0, 0), sigmaX=w * .12, sigmaY=5); fine /= fine.std() + 1e-6; out = smooth.copy(); y0 = h - s.shape[0]
    amount = np.interp(fy[y0:], (.47, .52, .66, .78, 1), (.008, .035, .035, .016, .012))[:, None]; out[y0:] = np.clip(smooth[y0:] * (1 + (np.clip(fine, -2.2, 2.6) * amount * 2.1)[..., None]), 0, 1)
    write("foyer-shoreline", tone(out, 1.05), size, ("the owner's wall art from several video frames, without the people. Waves and wet sand from media/tv-slides/landscape-10 (CC0)", OWNER[1]), note="people removed")


# ---------------------------------------------------------------- loft

def loft_tree():
    a, M, s = stacked("tree"); ref = np.load(CACHE / "tree.npz")["ref"].astype(np.float32) / 255; h, w = a.shape[:2]; H = h - 2 * M; W = w - 2 * M
    y = lambda q: M + int(q * H); band = (slice(y(.13), y(.24)), slice(M + int(.25 * W), M + int(.93 * W))); L = v.linear; ra, rr = L(v.to8(a)), L(v.to8(ref)); g = np.median(ra[band].reshape(-1, 3), 0) / np.median(rr[band].reshape(-1, 3), 0)
    t = np.clip((y(.19) - np.arange(h)) / (.08 * H), 0, 1)[:, None, None]; seen = cv2.erode((rr.sum(2) > .004).astype(np.uint8), np.ones((9, 9))).astype(np.float32); t = t * cv2.GaussianBlur(seen, (0, 0), 3)[..., None]; a = v.encode(ra * (1 - t) + np.clip(rr * g, 0, 1) * t).astype(np.float32)
    a, _ = light(a, M, (.488, .12, .51, .3), "#d3c8b2", 0.66); a = cut(v.sharpen(np.clip(a, 0, 1), .8 * s, 8), M, (.002, .003, .003, .002), size=(.48, .33), show=False, sides="br")
    a = heal(a, [(-.01, -.01), (.36, -.01), (.30, .035), (.12, .075), (-.01, .115)], (.30, .10), soft_edge=9)     # the corner no frame shows
    write("loft-tree-clouds", a, (.48, .33), roughness=0.35)


def loft_palm():
    a = got("palm", ((.1, -.032, .4, -.015), "#d3c8b2"), box=(.013, .006, .011, .008), level=0.92, sides="", size=(.48, .33))
    a = np.clip(a * np.array([1.05, 1.0, .95], np.float32), 0, 1)
    a = heal(a, ellipse(.722, .52, .030, .062), (-.085, .008), soft_edge=5); a = heal(a, ellipse(.765, .535, .02, .055), (.05, .012), soft_edge=5)     # a lamp in the glass
    a = recolor(a, [rect(.52, -.08, .84, .13)], (.30, .48), 12, .42)     # its glow
    write("loft-palm-beach", a, (.48, .33), roughness=0.35)


def loft_river():
    a = got("river", ((.1, -.034, .4, -.015), "#d3c8b2"), box=(.004, .005, .004, .003), level=0.95, sides="", size=(.48, .33)); write("loft-mountains-water", a, (.48, .33), roughness=0.35)


# ---------------------------------------------------------------- dining

def dining_blossom():
    a, M, s = stacked("blossom"); W, T = 1.264, .592; a, _ = light(a, M, (.45, -.04, 1.1, -.02), "#e9e9e5", 0.86); a = v.sharpen(np.clip(a, 0, 1), .8 * s, 8)
    for k, box, size, sides in ((1, (.004, .010, W - .378, .004), (.374, .592), "b"), (2, (.421, .008, W - .815, .004), (.403, .592), "tb"), (3, (.873, .004, .004, .006), (.398, .592), "tb")):
        p = cut(a, M, box, reach=.03, inset=4, sides=sides, bend=1, size=size, show=False)
        if k == 1: p = heal(p, [(-.02, -.02), (.80, -.02), (.62, .03), (.30, .10), (-.02, .19)], (0, .75), soft_edge=7)     # the corner no frame shows
        write(f"dining-blossom-{k}", p, size, roughness=0.7)


SHAPES = [("#b4434d", [(36, 23), (92, 23), (80, 39)]), ("#58a648", [(110, 23), (205, 23), (240, 68), (225, 90), (98, 42)]), ("#26385a", [(236, 23), (285, 23), (254, 53)]), ("#aa3444", [(303, 23), (312, 23), (312, 56), (282, 82), (265, 64)]),
          ("#26263a", [(254, 78), (286, 112), (234, 98)]), ("#5f9db0", [(312, 74), (312, 110), (294, 95)]), ("#bd6496", [(80, 60), (202, 102), (155, 160)]), ("#dcae3c", [(75, 82), (217, 243), (75, 191), (16, 176), (16, 152)]),
          ("#a83445", [(219, 114), (262, 262), (166, 172)]), ("#2c7f6d", [(232, 112), (312, 138), (312, 235), (285, 278)]), ("#d65645", [(68, 194), (142, 228), (145, 333), (70, 238)]), ("#27406e", [(157, 238), (277, 292), (175, 430), (163, 430)]),
          ("#c13a4b", [(119, 326), (143, 360), (147, 430), (48, 430)]), ("#45455f", [(262, 338), (289, 430), (192, 430)]), ("#eed867", [(309, 288), (309, 424), (272, 325)]), ("#7cc56c", [(16, 194), (58, 206), (112, 314), (36, 430), (16, 430)]), ("#2d86b5", [(16, 38), (71, 54), (16, 136)])]


def dining_geometric():
    """Too small in the video, so it is painted again in code over the shapes traced from it."""
    x0, y0, x1, y1 = 14, 22, 313, 431; S = 4; size = ((x1 - x0) / PPM, (y1 - y0) / PPM); h, w = (y1 - y0) * S, (x1 - x0) * S; base = rgb("#e9e8e3"); grain = noise((h, w), 10, 5, 3)
    a = np.ones((h, w, 3), np.float32) * base * (1 + .010 * grain[..., None]); wx, wy = noise((h, w), 90, 8) * 5, noise((h, w), 90, 9) * 5; gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    for k, (c, pts) in enumerate(SHAPES):
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.round((np.array(pts, np.float32) - [x0, y0]) * S).astype(np.int32)], 255); m = cv2.remap(m, gx + wx, gy + wy, cv2.INTER_LINEAR).astype(np.float32) / 255; m = np.clip(cv2.GaussianBlur(m, (0, 0), 3) * 1.6 - .3, 0, 1)
        inner = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5)), iterations=3), (0, 0), 7); wash = noise((h, w), 260, 20 + k, 3) * .5 + noise((h, w), 60, 60 + k, 3) * .22 + .10 * grain; streak = cv2.GaussianBlur(noise((h, w), 40, 90 + k, 2), (0, 0), sigmaX=2, sigmaY=40) * .5
        depth = 1 + .17 * (1 - inner) + .20 * wash + .12 * streak; col = 1 - (1 - rgb(c)) * np.clip(depth, .62, 1.18)[..., None]; a = a * (1 - m[..., None]) + np.clip(col, .03, 1) * m[..., None]
    write("dining-geometric", cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA), size, ("drawn in code after the owner's picture, shapes traced from the video", "made for this project"), 0.85, note="stand-in")


def coast(w, h, fit=(0.45871, 0.50698, 0.5005, -0.38766, -0.16921, 0.00655), k=3):
    """The land of the world in the projection of the owner's map. The fit was found by laying the coasts over the stacked frames."""
    m = np.zeros((h * k, w * k), np.uint8); L = []
    for f in json.loads((ROOT / "materials/globe-map-dark/ne_110m_land.json").read_text())["features"]:
        g = f["geometry"]
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            for ring in poly:
                r = np.array(ring, float); t = r[:, 1] / 90; y = fit[2] + fit[3] * t + fit[4] * t ** 3 + fit[5] * t ** 2
                for turn in (0, 360): L.append((np.stack([(fit[0] + fit[1] * (r[:, 0] + turn) / 180) * w * k, y * h * k], 1) * 16).round().astype(np.int32))
    cv2.fillPoly(m, L, 255, cv2.LINE_AA, 4); return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def dining_map():
    """Tones and relief from the video, coast lines from public domain map data laid exactly over them."""
    size = (.861, .551); a = got("map", ((.1, .61, .8, .635), "#e9e9e5"), box=(.024, .024, .024, .024), sides="", blur=1.0, level=0.9, size=size); h, w = a.shape[:2]; g = a @ np.array([.3, .5, .2], np.float32); X = np.arange(w) / w; Y = np.arange(h)[:, None] / h
    land = coast(w, h); clip = mask_of(a.shape, [rect(-.02, .52, .118, 1.02), rect(.90, .90, 1.02, 1.02), rect(.985, -.02, 1.02, 1.02), rect(-.02, -.02, .006, 1.02)], 0) > 0
    sea = ((cv2.dilate(land, np.ones((13, 13))) < .05) & ~clip & (Y < .84)).astype(np.float32); veil = sum(k * cv2.GaussianBlur(g * sea, (0, 0), q) for k, q in ((1, 25), (.01, 90), (1e-4, 260))) / np.maximum(sum(k * cv2.GaussianBlur(sea, (0, 0), q) for k, q in ((1, 25), (.01, 90), (1e-4, 260))), 1e-9); x = np.clip(g - veil, 0, 1)
    ice = np.clip((cv2.GaussianBlur(x, (0, 0), 1.2) - .06) / .05, 0, 1) * np.clip((Y - .84) / .02, 0, 1) * (X > .118); shape = np.maximum(land, ice)                                  # this map shows the ice shelves too
    tone_ = np.where(clip, 0, 1).astype(np.float32) * np.clip(cv2.GaussianBlur(shape, (0, 0), 1) * 1.6 - .6, 0, 1); body = cv2.GaussianBlur(x, (0, 0), 1.0); smooth = sum(k * cv2.GaussianBlur(body * tone_, (0, 0), q) for k, q in ((1, 6), (.02, 25), (1e-3, 120))) / np.maximum(sum(k * cv2.GaussianBlur(tone_, (0, 0), q) for k, q in ((1, 6), (.02, 25), (1e-3, 120))), 1e-9); body = body * tone_ + smooth * (1 - tone_)
    chalk = noise((h, w), 5, 3, 3); smear = noise((h, w), 150, 4, 4); rough = noise((h, w), 14, 9, 3); fine = body - cv2.GaussianBlur(body, (0, 0), 8); lum = np.clip((.20 + .85 * np.clip(body, 0, .5) + 1.1 * fine) * (1 + .05 * chalk + .05 * rough), .17, .62); ground = .150 + .010 * smear + .008 * chalk
    out = (ground * (1 - shape) + lum * shape)[..., None] * np.array([1.0, 1.0, 1.03], np.float32); write("dining-world-map", out.astype(np.float32), size, (OWNER[0] + ". Coast lines: Natural Earth 1:110m, public domain", OWNER[1]), 0.8)


# ---------------------------------------------------------------- kitchen, nook

def kitchen_sunflowers(): write("kitchen-sunflowers", paper(got("sunflower", ((.14, .19, .2, .25), "#e8e6e0"), blur=.9, box=(.003, .003, .003, .008), size=(.21, .261)), "#e9e7e1"), (.21, .261), roughness=0.75)


def scan(name, size, plate, tint="#e6e4de"):
    """A public domain scan on a sheet as large as the print on the wall. plate: where the scan lies on it, in fractions, measured in the video."""
    a = np.asarray(Image.open(ROOT / f"build/art/pd/{name}/a.jpg").convert("RGB")).astype(np.float32) / 255; W, H = round(size[0] * PPM), round(size[1] * PPM); x0, y0, x1, y1 = (round(q * s) for q, s in zip(plate, (W, H, W, H)))
    p = cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if a.shape[1] > x1 - x0 else cv2.INTER_CUBIC); out = np.ones((H, W, 3), np.float32); p = np.clip(p / .97, 0, 1); e = np.minimum.outer(np.minimum(np.arange(p.shape[0]), np.arange(p.shape[0])[::-1]), np.minimum(np.arange(p.shape[1]), np.arange(p.shape[1])[::-1])); e = np.clip(e / 4, 0, 1)[..., None]
    out[y0:y1, x0:x1] = 1 - (1 - p) * e; out = tone(out, 1.0, 0, .74); return out * rgb(tint)


def nook_botanicals():
    old = lambda work, page: (f"{work}, from a German atlas of medicinal plants of 1887, scan: {page}", "Public domain"); page = "https://commons.wikimedia.org/wiki/File:"
    write("nook-botanical-1", scan("olive", (.262, .348), (.035, .045, .975, .915)), (.262, .348), old("olive, colored plate", page + "Olea_europaea_-_K%C3%B6hler%E2%80%93s_Medizinal-Pflanzen-229.jpg"), 0.7)
    write("nook-botanical-4", scan("pepper", (.262, .359), (.045, .03, .97, .93)), (.262, .359), old("pepper, colored plate", page + "Capsicum_annuum_-_K%C3%B6hler%E2%80%93s_Medizinal-Pflanzen-027.jpg"), 0.7)
    for k, ref, size, box in ((2, ((.23, .05, .27, .15), "#e6e4de"), (.262, .348), (.024, .024, .031, .026)), (3, ((.03, .05, .05, .1), "#e6e4de"), (.262, .359), (.024, .024, .036, .027))):
        a = got(f"bot{k}", ref, box=box, blur=.5, sides="", size=size); h, w = a.shape[:2]
        if k == 2: orange = a[..., 0] - a[..., 2] > .28; strip = orange[int(.70 * h):int(.86 * h)]; part = v.linear(v.to8(a)); x0, x1, y0, y1 = int(.53 * w), int(.575 * w), int(.72 * h), int(.84 * h); g = np.median(part[y0:y1, int(.605 * w):int(.64 * w)].reshape(-1, 3), 0) / np.median(part[y0:y1, x0:x1].reshape(-1, 3), 0); t = (cv2.GaussianBlur(orange.astype(np.float32), (0, 0), 2) * np.clip((.590 * w - np.arange(w)) / (.018 * w) + .5, 0, 1)[None])[..., None]; t[:int(.6 * h)] = 0; a = v.encode(part * (1 + (g - 1) * t)).astype(np.float32)     # a strip of sun
        if k == 2: a = heal(a, [(.572, .665), (.602, .665), (.602, .90), (.572, .90)], (.034, .0), soft_edge=4)
        a = paper(a)
        if k == 2:                                            # what is left of the edges of the shadows
            m = mask_of(a.shape, [[(.78, .575), (.93, .60), (.93, .92), (.60, .92), (.50, .88), (.50, .62), (.62, .60), (.66, .63), (.76, .64)], [(.02, .38), (.115, .42), (.135, .56), (.11, .70), (.15, .77), (.13, .92), (.02, .92)], rect(.20, .82, .52, .92)]).astype(np.float32) / 255; ball = mask_of(a.shape, [ellipse(.675, .7795, .176, .130)]).astype(np.float32) / 255; m = cv2.GaussianBlur(m * (1 - ball), (0, 0), 2)[..., None]; a = a * (1 - m) + rgb("#e6e4de") * m
        m = cv2.GaussianBlur(mask_of(a.shape, [rect(.10, .915, .90, 1.02), rect(.60, -.05, 1.05, .025)]).astype(np.float32) / 255, (0, 0), 3)[..., None]; write(f"nook-botanical-{k}", tone(a * (1 - m) + rgb("#e6e4de") * m, 1.0, 0, 1.1), size, roughness=0.7)     # captions nobody can read


# ---------------------------------------------------------------- baths

def half_bath():
    s = (.305, .305)
    write("half-bath-black-stones", got("stones", ((.2, .02, .29, .08), "#dfdcd8"), size=s, blur=.7), s, roughness=0.75); write("half-bath-bamboo", got("bamboo", ((.05, -.032, .25, -.018), "#c5d8d8"), size=s, blur=.7), s, roughness=0.75)
    write("half-bath-pebble-arc", got("arc", ((.12, .02, .28, .05), "#d9d5d1"), box=(-.006, 0, 0, 0), size=s, blur=.7), s, roughness=0.75); write("half-bath-yellow-flowers", got("yellow", ((.05, -.03, .25, -.018), "#c5d8d8"), size=s, blur=.7, level=.95), s, roughness=0.75)


def cats():
    s = (.200, .305)
    write("hall-bath-cats-three", tone(got("cats3", ((.05, -.036, .15, -.024), "#A3AAAD"), box=(.002, .005, .001, .001), size=s, level=1.05), 1.12, .02, 1.05), s, roughness=0.55)
    write("hall-bath-cat-wipe", tone(got("catwipe", ((.05, -.036, .15, -.024), "#A3AAAD"), box=(.004, .003, .002, .002), size=s, level=1.05, sides=""), 1.05, .05, 1.05), s, roughness=0.55)
    a = got("catnapkin", ((.05, -.036, .15, -.024), "#A3AAAD"), box=(.001, .002, .001, .001), size=s, level=.95); h, w = a.shape[:2]
    y0, y1, x1 = int(.12 * h), int(.44 * h), int(.23 * w); part = a[y0:y1, :x1]; across = cv2.GaussianBlur(np.repeat(np.median(part, 0)[None], 9, 0), (0, 0), 1.5)[4]; aim = np.median(part[:, int(.05 * w):int(.12 * w)].reshape(-1, 3), 0); fade = np.clip(np.minimum(np.arange(y1 - y0), np.arange(y1 - y0)[::-1]) / 12, 0, 1)[:, None, None] * np.clip((x1 - np.arange(x1)) / 10, 0, 1)[None, :, None]
    a[y0:y1, :x1] = np.clip(part + (aim - across)[None] * fade * (cv2.GaussianBlur(part, (0, 0), 2).min(2, keepdims=True) > .2), 0, 1); write("hall-bath-cat-napkin", tone(a, 1.08, .06, 1.08), s, roughness=0.55)


def primary_bath(): write("primary-bath-pier", tone(got("pier", ((-.14, .1, -.13, .2), "#DDE2E5"), box=(.007, .003, .001, .002), level=.60, blur=.6, size=(.300, .320)), 1.0, .02), (.300, .320), roughness=0.55)


# ---------------------------------------------------------------- bedrooms, office

def primary_pink_trees():
    """Sharp frames with a lamp in the glass, and softer ones without it: the second fill the first where the lamp was."""
    size = (.805, .600); box = (-.021, -.012, -.008, -.008); A = [cut(v.sharpen(np.clip(stacked(n)[0], 0, 1), .7, 6), stacked(n)[1], box, size=size, show=False, sides="") for n in ("pinkA", "pink")]; h, w = A[0].shape[:2]
    G = [cv2.cvtColor((x * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY) for x in A]; hide = mask_of(A[0].shape, [rect(.44, -.1, .78, .19), rect(.04, .50, .24, .72)]); S = cv2.SIFT_create(4000); k0, d0 = S.detectAndCompute(G[0], 255 - hide); k1, d1 = S.detectAndCompute(G[1], None)
    m = [p for p, q in cv2.BFMatcher().knnMatch(d1, d0, k=2) if p.distance < .75 * q.distance]; H, _ = cv2.findHomography(np.float32([k1[p.queryIdx].pt for p in m]), np.float32([k0[p.trainIdx].pt for p in m]), cv2.USAC_MAGSAC, 3); B = cv2.warpPerspective(A[1], H, (w, h), borderMode=cv2.BORDER_REPLICATE)
    a, b = v.linear(v.to8(A[0])), v.linear(v.to8(B)); far = cv2.erode(255 - hide, np.ones((25, 25))) > 0; far &= (b.min(2) > .02); field = lambda x: cv2.GaussianBlur(x * far[..., None], (0, 0), 70); weight = cv2.GaussianBlur(far.astype(np.float32), (0, 0), 70)[..., None]; b = b * (field(a) / weight) / np.maximum(field(b) / weight, 1e-4)
    t = cv2.GaussianBlur(mask_of(a.shape, [[(.44, -.1), (.80, -.1), (.80, .06), (.76, .13), (.70, .17), (.50, .17), (.44, .08)], rect(.06, .50, .195, .655)]).astype(np.float32) / 255, (0, 0), 7)[..., None]; a = a * (1 - t) + b * t
    white = np.percentile(a[int(.2 * h):int(.8 * h), int(.004 * w):int(.018 * w)].reshape(-1, 3), 60, 0); a = v.encode(soft(a / white * v.linear(v.to8(rgb("#e4e3de"))[None])[0])).astype(np.float32)
    a = heal(a, rect(.850, .755, .985, .975), (-.150, .0), soft_edge=16)     # initials
    write("primary-pink-trees", a, size, roughness=0.6)


def primary_mountains():
    s = (.572, .860); write("primary-mountains", tone(got("mountains", ((-.09, .2, -.04, .7), "#C9C6C1"), box=(.022, .008, .008, .008), level=.75, blur=.55, sides="", size=s), 1.0, .02), s, roughness=0.55)


def primary_small_photo(): s = (.234, .274); write("primary-small-photo", tone(fill(slide(9, (.1, 0, .75, 1)), s), 1.05, 0, .92), s, slide_source(9), 0.5)


def office():
    s = (1.187, .597); write("office-abstract", got("abstract", ((.3, -.05, .9, -.03), "#c8c493"), box=(.011, .010, .012, .011), level=.92, size=s), s, roughness=0.7)
    s = (.308, .288); write("office-small-dark", got("odark", ((.05, -.04, .25, -.02), "#c8c493"), box=(.022, .010, .012, .012), blur=.5, sides="", size=s), s, roughness=0.55)
    s = (.22, .25); write("office-blossom", got("oblossom", ((.03, -.03, .19, -.015), "#c8c493"), box=(.003, .003, .012, .003), blur=.5, sides="", size=s), s, roughness=0.75)
    s = (.152, .142); write("office-green-frame", tone(fill(slide(2, (.1, .05, .9, .95)), s), 1.05, 0, .95), s, slide_source(2), 0.5)


def bedroom_a():
    s = (.27, .18); write("bedroom-a-forest", got("forest", ((.02, .001, .25, .004), "#e2ddd0"), level=.85, box=(.001, .001, .002, .002), sides="", size=s), s, roughness=0.55)


# ---------------------------------------------------------------- cat over the sink: a lamp hides its lettering

FONTS = pathlib.Path("/usr/share/fonts")


def letters(text, font, box, shape, slant=0.0, weight=None, scale=4):
    """Coverage of text drawn into box (fractions of the picture), stretched to fill it."""
    H, W = shape[:2]; x0, y0, x1, y1 = box; f = ImageFont.truetype(str(FONTS / font), 400)
    if weight: f.set_variation_by_axes([weight])
    l, t, r, b = f.getbbox(text); im = Image.new("L", (r - l + 8, b - t + 8)); ImageDraw.Draw(im).text((4 - l, 4 - t), text, 255, f); g = np.asarray(im).astype(np.float32) / 255; h, w = g.shape; k = slant * (y1 - y0) * H
    A = cv2.getAffineTransform(np.float32([[0, h], [w, h], [0, 0]]), np.float32([[x0 * W * scale, y1 * H * scale], [(x1 * W - k) * scale, y1 * H * scale], [(x0 * W + k) * scale, y0 * H * scale]])); g = cv2.warpAffine(cv2.GaussianBlur(g, (0, 0), 1.5), A, (W * scale, H * scale), flags=cv2.INTER_LINEAR); return cv2.resize(g, (W, H), interpolation=cv2.INTER_AREA)


def cat_sink():
    size = (.195, .285); a = got("catsink", gain=(.95, 1.03, 1.12), box=(.002, .003, .003, -.004), sides="", size=size, blur=.7); a = tone(a, 1.10, .04, 1.08); h, w = a.shape[:2]; y = int(.232 * h); blue = np.median(a[int(.235 * h):int(.27 * h), int(.3 * w):int(.45 * w)].reshape(-1, 3), 0); G = np.arange(h)[:, None, None] / h
    y = int(.214 * h); ground = np.ones((y, w, 3), np.float32) * blue * (1 + .025 * noise((y, w), 40, 11)[..., None]); dark = rgb("#1d2b38"); S = 6; cv = np.zeros((y * S, w * S), np.uint8)
    from math import comb
    def curl(pts, thick):                                     # both sides alike
        P = np.array(pts, np.float32); u = np.linspace(0, 1, 260)[:, None]; n = len(P) - 1; C = sum(comb(n, k) * u ** k * (1 - u) ** (n - k) * P[k] for k in range(n + 1))
        for i, (cx, cy) in enumerate(C):
            for q in (cx, 1 - cx): cv2.circle(cv, (int(q * w * S), int(cy * h * S)), max(2, int(S * thick * (.3 + .7 * np.sin(np.pi * i / 259)))), 255, -1, cv2.LINE_AA)
    curl([(.715, .172), (.70, .195), (.76, .205), (.90, .200), (.96, .185), (.94, .165), (.90, .172)], 1.1); curl([(.735, .165), (.715, .185), (.75, .197), (.79, .188), (.775, .170)], .8); curl([(.80, .178), (.80, .200), (.88, .197), (.885, .172), (.85, .168), (.84, .180)], 1.2); curl([(.92, .200), (.95, .172), (.985, .165), (.975, .186)], .7); curl([(.74, .160), (.80, .172), (.86, .160), (.93, .162)], .6)
    curl([(.985, .020), (.93, .010), (.87, .010), (.855, .028), (.885, .030)], 1.0); curl([(.985, .020), (.985, .055), (.965, .085), (.945, .068), (.965, .055)], 1.0); curl([(.93, .012), (.95, .030), (.985, .045)], .7); curl([(.985, .09), (.965, .11), (.985, .135)], .8)
    line = cv2.resize(cv, (w, y), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; serif = "google-noto-vf/NotoSerif[wght].ttf"; big = np.maximum(letters("BLACK", serif, (.215, .046, .600, .152), a.shape, .30, 800), letters("CAT", serif, (.625, .046, .865, .152), a.shape, .22, 800)); small = letters("& SINK CO.", "open-sans/OpenSans-BoldItalic.ttf", (.345, .169, .690, .201), a.shape); rim = np.clip(cv2.dilate(big, np.ones((5, 5))) - big, 0, 1)[:y, :, None] * .5
    full = ground * (1 - rim) + rgb("#c9b9ab") * rim; t = np.maximum(np.maximum(big, small)[:y], line)[..., None] * .94; full = cv2.GaussianBlur(full * (1 - t) + dark * t, (0, 0), .8); e = np.clip((y - np.arange(y)) / 8, 0, 1)[:, None, None]; a[:y] = a[:y] * (1 - e) + full * e
    write("hall-bath-cat-sink", a, size, (OWNER[0] + ", lettering under the lamp glare set again", OWNER[1]), roughness=0.55)


# ---------------------------------------------------------------- office beach, bedroom b

def office_beach():
    s = (.51, .345); a = got("obeach", gain=(1.0, 1.22, 1.28), level=1.05, box=(.003, .004, .004, .003), sides="", size=s); a = recolor(a, [rect(-.05, .84, .60, 1.05)], (.62, .74), 14); a = heal(a, [(.415, .70), (.52, .70), (.53, .97), (.43, .97)], (-.125, .012), soft_edge=6); write("office-beach", a, s, note="the small figure is gone", roughness=0.35)


def straight(a, corners, box):
    """Puts the four corners (fractions) of an inner panel onto the straight box."""
    h, w = a.shape[:2]; f = lambda p: np.float32(p) * [w, h]; x0, y0, x1, y1 = box; return cv2.warpPerspective(a, cv2.getPerspectiveTransform(f(corners).astype(np.float32), f([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).astype(np.float32)), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def bedroom_b():
    s = (.28, .445); write("bedroom-b-poster-1", tone(got("poster1", gain=(1.0, 1.24, 1.55), box=(.002, .003, .003, .003), sides="", size=s), 1.05, .03, 1.1), s, roughness=0.6)
    a = tone(got("poster2", ((.03, .41, .25, .44), "#e6e5e1"), sides="", size=s), 1.15, .02, 1.1); h, w = a.shape[:2]; box = (.066, .052, .952, .884); p = straight(a, [(.072, .052), (.955, .043), (.948, .880), (.066, .882)], box); m = mask_of(a.shape, [rect(*box)])[..., None].astype(np.float32) / 255; m = cv2.GaussianBlur(m, (0, 0), .7)[..., None]; sheet = np.ones_like(a) * rgb("#e8e7e3"); a = sheet * (1 - m) + p * m
    t = letters("THE WEB SLINGER", "open-sans/OpenSans-Bold.ttf", (.275, .900, .745, .934), a.shape)[..., None]; a = a * (1 - t) + rgb("#2a2022") * t; write("bedroom-b-poster-2", a, s, roughness=0.6)
    write("bedroom-b-poster-3", tone(got("poster3", ((.03, -.05, .25, -.02), "#c6c4c1"), box=(.002, .002, .003, .003), sides="", size=s), 1.05, .03, 1.05), s, roughness=0.6)
    s = (.584, .884); a = tone(got("poster4", ((.05, -.1, .55, -.03), "#c6c4c1"), box=(.018, .020, .018, .020), sides="", size=s), 1.1, .03, 1.05); a = heal(a, rect(.905, .945, 1.01, 1.01), (-.11, 0), soft_edge=6); write("bedroom-b-poster-4", a, s, roughness=0.5)
    s = (.424, .584); a = tone(got("poster5", ((.05, -.07, .4, -.02), "#c6c4c1"), box=(.014, .014, .016, .021), sides="", size=s), 1.05, .02, 1.05); write("bedroom-b-poster-5", a, s, roughness=0.5)
    s = (.45, .61); a = tone(got("poster6", ((.05, -.07, .4, -.02), "#c6c4c1"), box=(.001, .001, .001, .001), sides="", size=s), 1.05, .03, 1.05); m = cv2.GaussianBlur(mask_of(a.shape, [rect(-.02, .9855, 1.02, 1.02), rect(.885, .955, 1.02, 1.0)]).astype(np.float32) / 255, (0, 0), 1)[..., None]; a = a * (1 - m) + rgb("#0e0d0f") * m; write("bedroom-b-poster-6", a, s, roughness=0.5)
    s = (.41, .41); a = got("hero", ((-.025, .1, -.01, .3), "#c6c4c1"), box=(.006, .006, .006, .004), level=.75, sides="", size=s); a = heal(a, [(.55, 1.02), (.55, .955), (.62, .915), (.72, .905), (.82, .925), (.88, .97), (.88, 1.02)], (-.33, -.02), soft_edge=9); a = heal(a, rect(-.02, .885, .055, .985), (.07, 0), soft_edge=5); write("bedroom-b-canvas", tone(a, 1.05, .02, 1.1), s, roughness=0.75)


def bedroom_b_drawing():
    """The lamp hides most of it. Loose ink lines like the ones that show, on the same sheet, without the writing."""
    s = (.365, .36); S = 3; W, H = round(s[0] * PPM) * S, round(s[1] * PPM) * S; ink = np.zeros((H, W), np.float32); rng = np.random.default_rng(12)
    def stroke(pts, width, start=.15, end=.05):
        P = np.array(pts, np.float32) * [W, H]; t = np.linspace(0, 1, 500); n = len(P) - 1; from math import comb
        C = sum(comb(n, i) * t[:, None] ** i * (1 - t[:, None]) ** (n - i) * P[i] for i in range(n + 1)); r = width * S * (start + (1 - start) * np.sin(np.pi * np.clip(t * .95 + .05, 0, 1)) ** .8) * (1 - (1 - end) * np.clip((t - .75) / .25, 0, 1) ** 1.5)
        for (x, y), q in zip(C, r): cv2.circle(ink, (int(x * 8), int(y * 8)), max(4, int(q * 8)), 1.0, -1, cv2.LINE_AA, 3)
    lines = [([(.33, .285), (.42, .235), (.60, .225), (.80, .300), (.86, .42)], 1.7), ([(.30, .305), (.40, .275), (.52, .235), (.68, .285), (.78, .40)], 1.2), ([(.31, .315), (.44, .315), (.50, .250), (.62, .290), (.74, .42)], 2.2), ([(.26, .375), (.38, .375), (.50, .400), (.66, .370), (.80, .50)], 2.0), ([(.24, .395), (.36, .350), (.46, .420), (.62, .400), (.72, .53)], 1.2), ([(.27, .405), (.40, .420), (.54, .390), (.66, .450), (.78, .56)], 1.5),
             ([(.33, .475), (.42, .440), (.54, .455), (.66, .490), (.74, .62)], 1.4), ([(.30, .500), (.42, .470), (.52, .500), (.64, .520), (.71, .64)], 2.1), ([(.32, .525), (.42, .515), (.52, .525), (.60, .560), (.68, .66)], 1.2), ([(.80, .24), (.90, .36), (.84, .52), (.76, .68)], 2.4), ([(.76, .26), (.85, .38), (.80, .52), (.73, .66)], 1.1), ([(.60, .60), (.66, .66), (.72, .69), (.76, .68)], 1.6)]
    for p, q in lines: stroke(p, q)
    for x, y, k in ((.50, .318, 1.0), (.46, .388, .7), (.55, .470, .8)):            # almond shapes between the lines
        stroke([(x - .085 * k, y + .008), (x - .03, y - .034 * k), (x + .05, y - .026 * k), (x + .095 * k, y + .010)], 1.9); stroke([(x - .085 * k, y + .008), (x - .02, y + .030 * k), (x + .05, y + .030 * k), (x + .095 * k, y + .010)], 1.3)
        for i in range(4): stroke([(x - .045 + .022 * i, y - .012 * k), (x - .025 + .022 * i, y + .004), (x - .010 + .024 * i, y + .016 * k)], .8)
    ink = cv2.resize(cv2.GaussianBlur(ink, (0, 0), 1.2), (W // S, H // S), interpolation=cv2.INTER_AREA); h, w = ink.shape; ink = np.clip(ink * (.90 + .10 * noise((h, w), 6, 4)), 0, 1)[..., None]; a = np.ones((h, w, 3), np.float32) * rgb("#e7e5df") * (1 + .006 * noise((h, w), 4, 2)[..., None]); a = a * (1 - ink) + rgb("#1f1e20") * ink
    write("bedroom-b-drawing", a, s, ("drawn in code after the few lines that show in the video", "made for this project"), 0.85, note="stand-in")


# ---------------------------------------------------------------- craft room

def family_sky():
    a = np.asarray(Image.open(ROOT / "build/art/pd/swirl/a.jpg").convert("RGB")).astype(np.float32) / 255; h, w = a.shape[:2]; s = (.922, .622); a = cv2.resize(a[int(.008 * h):int(.925 * h), int(.012 * w):int(.982 * w)], (round(s[0] * PPM), round(s[1] * PPM)), interpolation=cv2.INTER_AREA)     # the print is a little wider than the painting
    a = tone(a, .92, 0, .78) * np.array([.96, 1.02, .93], np.float32) * .93 + .035; write("family-night-sky", a, s, ("painting of 1889, scan: https://commons.wikimedia.org/wiki/File:Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg, toned like the print in the video", "Public domain"), 0.6)


def family_bamboo():
    s = (.284, .894); a = got("tallbamboo", ((.05, -.03, .3, .005), "#7D9DBB"), box=(.015, .038, .015, .006), blur=.8, sides="", size=s); h, w = a.shape[:2]; hidden = mask_of(a.shape, [[(.24, .575), (1.03, .555), (1.03, 1.03), (.10, 1.03), (.155, .82), (.225, .67)]]) > 0
    b = a.copy(); b[hidden] = np.nan; near = lambda sg: np.stack([cv2.GaussianBlur(np.where(hidden | (a.min(2) < .8 * a.max()), 0, 1).astype(np.float32) * np.nan_to_num(b[..., c]), (0, 0), sg) for c in range(3)], -1); m = np.where(hidden, 0, 1).astype(np.float32); g = a.mean(2); lit = cv2.dilate(cv2.GaussianBlur(np.where(hidden, 0, g), (0, 0), 3), np.ones((91, 91))); ok = (m * (g > .86 * lit)).astype(np.float32)
    light_ = sum(k * cv2.GaussianBlur(a * ok[..., None], (0, 0), q) for k, q in ((1, 30), (.01, 120), (1e-4, 400))) / np.maximum(sum(k * cv2.GaussianBlur(ok, (0, 0), q) for k, q in ((1, 30), (.01, 120), (1e-4, 400))), 1e-9)[..., None]; r = np.clip(a / light_, 0, 1.02)
    def moved(dx, dy, poly):
        M = np.float32([[1, 0, -dx * w], [0, 1, -dy * h]]); src = np.where(hidden[..., None], 1.0, r).astype(np.float32); src = src * (q := cv2.GaussianBlur(mask_of(a.shape, [poly]).astype(np.float32) / 255, (0, 0), 5)[..., None]) + (1 - q); return cv2.warpAffine(src, M, (w, h), borderValue=(1, 1, 1))
    def scaled(k, src, dst, poly):                             # a piece of the stalk, smaller
        q = cv2.GaussianBlur(mask_of(a.shape, [poly]).astype(np.float32) / 255, (0, 0), 4)[..., None]; z = np.where(hidden[..., None], 1.0, r).astype(np.float32) * q + (1 - q); return cv2.warpAffine(z, np.float32([[k, 0, (dst[0] - k * src[0]) * w], [0, k, (dst[1] - k * src[1]) * h]]), (w, h), borderValue=(1, 1, 1))
    tall = [(.40, .20), (.60, .20), (.62, .30), (.98, .28), (.98, .36), (.62, .40), (.50, .46), (.46, .62), (.30, .62), (.20, .42), (.36, .30)]; stalk = [(.40, .285), (.52, .285), (.41, .56), (.27, .56)]
    main = moved(.175, -.36, tall); second = moved(.345, -.715, [(.40, .20), (.62, .20), (.60, .30), (.36, .30)]); more = scaled(.70, (.470, .285), (.670, .562), stalk); leaves = scaled(.70, (.470, .285), (.592, .748), stalk) * scaled(.8, (.70, .30), (.72, .86), [(.52, .20), (1.0, .18), (1.0, .37), (.60, .37)])
    e = cv2.GaussianBlur(cv2.dilate(hidden.astype(np.uint8), np.ones((7, 7))).astype(np.float32), (0, 0), 5)[..., None]; new = main * second * more * leaves; r = np.where(hidden[..., None], 1, r); out = (r * (1 - e) + new * e) * rgb("#cdb18b") * (1 + .012 * noise((h, w), 120, 7)[..., None]); write("family-bamboo", out, s, (OWNER[0] + ", the lower right, hidden by folders, continued from the rest", OWNER[1]), 0.7)


def family_kids():
    s = (.30, .22); write("family-kids-1", got("boom", gain=(1.0, 1.08, 1.22), level=1.05, box=(.002, .002, .002, .002), size=s), s, roughness=0.75)
    s = (.28, .20); write("family-kids-2", tone(got("eye1", gain=(3.0, 3.4, 3.7), box=(.004, .004, .006, .004), size=s), 1.05, .02), s, roughness=0.75)
    s = (.28, .23); write("family-kids-3", tone(got("eye2", gain=(1.05, 1.15, 1.25), level=1.15, box=(.002, .002, .004, .003), size=s), 1.0, .03), s, roughness=0.75)
    s = (.436, .316); write("family-kids-4", got("sunset", gain=(1.0, 1.08, 1.2), box=(.003, .008, .012, .004), sides="", size=s), s, roughness=0.75)
    s = (.28, .21); write("family-kids-5", got("geo", ((.05, .22, .25, .235), "#EDEBE6"), box=(.002, .002, .002, .003), size=s), s, roughness=0.75)
    s = (.30, .23); a = got("stripes", ((-.03, .1, -.015, .2), "#EDEBE6"), box=(.003, .003, .008, .004), sides="", size=s); h, w = a.shape[:2]     # the drawings in the white band go
    up = [(0, 285), (60, 262), (120, 235), (180, 210), (240, 192), (300, 184), (360, 184), (420, 196), (480, 215), (540, 240), (600, 262), (660, 280), (720, 292), (780, 290), (840, 272), (900, 245), (960, 215), (1020, 200), (1080, 203), (1140, 220), (1200, 245)]; down = [(0, 622), (60, 592), (120, 565), (180, 545), (240, 540), (300, 545), (360, 560), (420, 583), (480, 605), (540, 618), (600, 620), (660, 612), (720, 594), (780, 565), (840, 525), (900, 497), (960, 483), (1020, 483), (1080, 495), (1140, 515), (1200, 540)]; q = lambda p, d=0: [((x - 12) / 1200 if x == 0 else (x + 12) / 1200 if x == 1200 else x / 1200, (y + d) / 920) for x, y in p]
    a = heal(a, [(.175, .125), (.275, .125), (.275, .23), (.175, .23)], (.105, -.02), soft_edge=5); a = heal(a, q(up[7:17], 6) + [(.80, .17), (.66, .12), (.50, .12), (.36, .17)], (-.30, -.085), soft_edge=8)
    yy = np.interp(np.arange(w) / w * 1200, [p[0] for p in up], [p[1] for p in up]) / 920 * h; band = cv2.GaussianBlur(mask_of(a.shape, [q(up, -2) + q(down, -5)[::-1]]).astype(np.float32) / 255, (0, 0), 1.4)[..., None]; sheet = rgb("#e6e4de") * (1 + .018 * noise((h, w), 60, 6)[..., None]) * (1 - .05 * np.exp(-np.abs(np.arange(h)[:, None] - yy) / 3)[..., None]); write("family-kids-6", a * (1 - band) + sheet * band, s, (OWNER[0] + ", drawings in the white band left out", OWNER[1]), 0.75, note="white band emptied")


# The collage frame, in centimeters from its upper left corner: left, top, right, bottom of the blocks and of the windows in them. Measured in one oblique frame.
BLOCKS = ((1, .8, 18.5, 12.6), (17.4, 0, 28.6, 12.4), (28, 1.2, 43.6, 13), (0, 12.2, 13, 29.6), (12.6, 12, 34, 29.8), (33.4, 12.6, 46, 29.4), (2.4, 29, 18, 40.6), (17.4, 29.2, 30, 42), (29.4, 28.8, 45, 41))
WINDOWS = ((2.6, 2.4, 17, 11.2), (19, 1.8, 27, 10.6), (29.6, 3, 42, 11.4), (2.4, 13.8, 10.6, 27.8), (14.2, 13.6, 32.6, 28), (35.2, 14.2, 43.4, 27.4), (4, 30.6, 16.8, 38.9), (19.4, 31.2, 28, 40), (31, 30.4, 43.4, 39))


def family_collage():
    """One texture as large as the frame, so every window shows what lies at its place."""
    W, H = 46, 42; a = np.ones((round(.42 * PPM), round(.46 * PPM), 3), np.float32) * .03; px = lambda c: round(c / 100 * PPM); SHOW = ((1, (0, 0, 1, 1)), (3, (.2, 0, .9, 1)), (6, (0, 0, 1, 1)), (8, (.25, 0, .75, 1)), None, (10, (.4, 0, .9, 1)), (13, (0, 0, 1, 1)), (11, (.1, 0, .9, 1)), (5, (0, 0, 1, 1)))
    for (x0, y0, x1, y1), k in zip(WINDOWS, SHOW):
        x0, y0, x1, y1 = x0 - .3, y0 - .3, x1 + .3, y1 + .3; w, h = px(x1) - px(x0), px(y1) - px(y0)
        if k: p = tone(fill(slide(*k), (w / PPM, h / PPM)), 1.05, 0, .9)
        else: t = script((h, w))[..., None]; p = np.ones((h, w, 3), np.float32) * rgb("#e4e4e1") * (1 - t) + rgb("#3c3b3d") * t
        a[px(y0):px(y0) + h, px(x0):px(x0) + w] = p
    write("family-collage", a, (.46, .42), slide_source(*[k[0] for k in SHOW if k]), 0.5, note="landscapes in place of family photos")


def script(shape, S=6):
    """The word on the card in the middle, in script with flourishes."""
    h, w = shape; im = Image.new("L", (w * S, h * S)); d = ImageDraw.Draw(im); f = ImageFont.truetype(str(FONTS / "urw-base35/Z003-MediumItalic.otf"), int(.46 * h * S)); l, t, r, b = f.getbbox("Family"); d.text(((w * S - r - l) / 2, .47 * h * S - (b + t) / 2), "Family", 255, f); g = np.asarray(im).copy()
    def curl(pts, thick):
        P = np.array(pts, np.float32) * [w * S, h * S]; u = np.linspace(0, 1, 400)[:, None]; n = len(P) - 1; from math import comb
        for i, c in enumerate(sum(comb(n, k) * u ** k * (1 - u) ** (n - k) * P[k] for k in range(n + 1))): cv2.circle(g, (int(c[0]), int(c[1])), max(2, int(S * thick * (.35 + .65 * np.sin(np.pi * i / 399)))), 255, -1, cv2.LINE_AA)
    curl([(.22, .76), (.45, .62), (.70, .92), (.90, .66), (.80, .58), (.74, .70)], .9); curl([(.30, .82), (.45, .74), (.58, .86), (.72, .82)], .6); curl([(.24, .24), (.40, .12), (.60, .30), (.78, .16)], .7); curl([(.40, .90), (.48, .84), (.54, .95), (.60, .88)], .5)
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


JOBS = dict(foyer=(foyer_shoreline, foyer_lighthouse), loft=(loft_tree, loft_palm, loft_river), dining=(dining_blossom, dining_geometric, dining_map), kitchen=(kitchen_sunflowers,), nook=(nook_botanicals,), half_bath=(half_bath,), hall_bath=(cat_sink, cats), primary_bath=(primary_bath,),
            primary_bedroom=(primary_pink_trees, primary_mountains, primary_small_photo), office=(office, office_beach), bedroom_a=(bedroom_a,), bedroom_b=(bedroom_b, bedroom_b_drawing), family_room=(family_sky, family_bamboo, family_kids, family_collage))

if __name__ == "__main__":
    names = sys.argv[1:]
    if names[:1] == ["stack"]:
        CACHE.mkdir(parents=True, exist_ok=True)
        for n in names[1:] or C: keep_stack(n)
    else:
        for room, jobs in JOBS.items():
            for job in jobs:
                if not names or room in names or job.__name__ in names: print(job.__name__, flush=True); job()
