#!/usr/bin/env -S uv run --quiet --with numpy --with scipy --with opencv-python-headless python
"""Paints the leaves, needle sprays, and fern fronds of the trees and the woods onto one shared picture.

    pipeline/leaves.py            writes build/plants/leaves-trees/ leaves.png, leaves-shape.png, cells.json

leaves.png        color with an outline (alpha), as the plant really is, without light on it
leaves-shape.png  red = right and green = up of the surface, 0.5 is flat. Blue = shade from neighbors, 1 is open

Nothing here is a photo. Outlines, veins, and needles are drawn from the plants' descriptions. A twig in the picture has
its leaves in exactly the places where grow_trees.py puts the single leaves of the same twig, so the near and the far
version of a tree look the same.
"""
import json, pathlib
from multiprocessing import Pool
import cv2, numpy as np
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent.parent
UNIT, GRID, SS = 128, 16, 3                       # a cell is measured in units of 128 pixels, on 16 by 16 of them. Painted 3 times larger
lin = lambda h: np.array([((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in bytes.fromhex(h.lstrip("#"))])
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# ---------------------------------------------------------------- the species

# half: right half of the outline, from the stalk to the tip, x across, y along, in leaf lengths
LEAF = {
    "red-maple": dict(half=[(0, .03), (.09, .0), (.20, .035), (.33, .13), (.27, .185), (.265, .25), (.37, .37), (.46, .62), (.35, .575), (.26, .53), (.165, .47), (.19, .59), (.225, .70), (.165, .74), (.125, .84), (.06, .91), (0, 1)],
                      veins=[(.33, .13), (.46, .62)], teeth=.020, color="#5d8436", vein="#98ab5c", stalk="#8f5a48", sides=0),
    "norway-maple": dict(half=[(0, .06), (.07, .0), (.20, .015), (.42, .06), (.36, .12), (.30, .19), (.44, .24), (.52, .30), (.62, .53), (.48, .47), (.43, .58), (.32, .49), (.165, .43), (.18, .56), (.28, .73), (.16, .71), (.13, .85), (.065, .81), (0, 1)],
                         veins=[(.42, .06), (.62, .53)], teeth=.004, color="#4b7430", vein="#86a050", stalk="#7d8a4a", sides=0),
    "red-oak": dict(half=[(0, 0), (.035, .06), (.06, .13), (.17, .19), (.25, .26), (.19, .285), (.14, .30), (.22, .37), (.34, .48), (.26, .50), (.165, .475), (.22, .58), (.32, .71), (.23, .70), (.135, .655), (.15, .76), (.19, .87), (.10, .85), (.055, .90), (0, 1)],
                    veins=[(.25, .26), (.34, .48), (.32, .71), (.19, .88)], teeth=.004, color="#668c3a", vein="#a5b465", stalk="#94934f", sides=0),
    "stewartia": dict(half=[(0, 0), (.06, .05), (.15, .16), (.215, .32), (.23, .48), (.19, .66), (.11, .83), (.045, .94), (0, 1)], veins=[], teeth=.007, color="#567d33", vein="#93a95a", stalk="#8f8850", sides=6),
    "dogwood": dict(half=[(0, 0), (.08, .05), (.20, .17), (.285, .34), (.28, .52), (.20, .70), (.095, .86), (.035, .95), (0, 1)], veins=[], teeth=0, color="#587f34", vein="#a0b368", stalk="#88884e", sides=5, curved=1),
    "crabapple": dict(half=[(0, 0), (.09, .05), (.19, .17), (.25, .34), (.235, .53), (.165, .72), (.08, .88), (.03, .96), (0, 1)], veins=[], teeth=.016, color="#4c722f", vein="#86984f", stalk="#8b6a48", sides=6),
    "birch": dict(half=[(0, 0), (.12, .035), (.26, .13), (.32, .27), (.28, .44), (.185, .64), (.09, .82), (.03, .94), (0, 1)], veins=[], teeth=.022, color="#6b9440", vein="#a4b968", stalk="#94934f", sides=7),
    "shrub": dict(half=[(0, 0), (.07, .06), (.17, .19), (.23, .37), (.225, .55), (.16, .75), (.075, .90), (.03, .97), (0, 1)], veins=[], teeth=.004, color="#5f8a3a", vein="#93a75a", stalk="#8f8850", sides=5, curved=1),
    "ivy": dict(half=[(0, .10), (.10, .0), (.27, .05), (.42, .22), (.30, .32), (.26, .42), (.20, .58), (.11, .82), (.04, .94), (0, 1)], veins=[(.42, .22)], teeth=0, color="#33532a", vein="#8ea37a", stalk="#6a6a44", sides=0),
}
# A twig: length, how many leaves, two at a time or one, length of a leaf and its stalk in meters, size of its picture in meters
TWIG = {
    "red-maple": dict(L=.26, n=10, pair=True, leaf=.096, stalk=.036, stem="#7a5a48", young="#8fa64c"),
    "norway-maple": dict(L=.26, n=10, pair=True, leaf=.118, stalk=.046, stem="#6e6040", young="#7d9a45"),
    "red-oak": dict(L=.24, n=8, pair=False, leaf=.150, stalk=.03, stem="#6b5f48", young="#9aae52", tip=True),
    "stewartia": dict(L=.27, n=11, pair=False, leaf=.072, stalk=.008, stem="#7d5f45", young="#86a349"),
    "dogwood": dict(L=.20, n=8, pair=True, leaf=.095, stalk=.012, stem="#6d5a50", young="#8ea651", tip=True),
    "crabapple": dict(L=.24, n=11, pair=False, leaf=.066, stalk=.022, stem="#6a5546", young="#7f9a46"),
    "birch": dict(L=.30, n=11, pair=False, leaf=.068, stalk=.018, stem="#6d5644", young="#9cb556"),
    "shrub": dict(L=.24, n=11, pair=False, leaf=.066, stalk=.006, stem="#7a6b48", young="#a1b957"),
    "ivy": dict(L=.26, n=8, pair=False, leaf=.062, stalk=.035, stem="#5d5642", young="#6f8f45"),
}
TWIGS = 2                                          # pictures of twigs per species
SPRAY = {"hemlock": (3, .36, .36), "spruce": (2, .39, .52), "pine": (2, .40, .40), "fern": (2, .41, .82)}      # how many, width and length in meters


def arrangement(kind, k):
    """The leaves of twig number k: where each starts, where it points, which way it faces, its length, look, and tint. z along the twig, y out of the picture."""
    t = TWIG[kind]; rng = np.random.default_rng(1000 + 17 * k + sum(map(ord, kind))); L, n = t["L"], t["n"]; s = np.linspace(0, 1, 7)
    line = np.stack([np.cumsum(rng.normal(0, .035, 7)) * L * .7 + .05 * L * np.sin(s * 3 + k), -.10 * L * s ** 2 + np.cumsum(rng.normal(0, .02, 7)) * L * .4, s * L], 1); line -= line[0]; out = []
    for j in range(n):
        pair = j // 2 if t["pair"] else j; steps = (n + 1) // 2 if t["pair"] else n; u = .16 + .84 * (pair + .5) / steps
        if t.get("tip"): u = 1 - .72 * (1 - u) ** 1.25                       # oaks and dogwoods crowd their leaves at the end
        last = j == n - 1; u = 1.0 if last else u; side = (1 if j % 2 else -1); p = np.array([np.interp(u, s, line[:, a]) for a in range(3)])
        a = np.radians(rng.normal(12 if last else 62 - 26 * u, 9)) * side; d = np.array([np.sin(a), rng.normal(-.12, .16), np.cos(a)]); size = rng.normal(1, .11) * (.78 + .36 * np.sin(np.pi * min(.15 + u * .8, 1)))
        q = p + unit(d + [0, .5, 0]) * t["stalk"] * size * (.55 if last else 1); face = unit(np.array([rng.normal(0, .26), 1, rng.normal(.10, .24)])); d = unit(d + [0, -.18, 0])
        tint = np.exp(rng.normal(0, .09)) * np.exp(rng.normal(0, .035, 3)); young = np.clip((u - .55) * 1.4, 0, 1) * .5
        out.append(dict(start=p, base=q, along=d, face=face, length=t["leaf"] * size, look=int(rng.integers(2)), tint=tint * (1 - young) + young * lin(t["young"]) / lin(LEAF[kind]["color"]), u=u))
    return line, out


for _n, _t in TWIG.items():                         # pictures are cropped to the twigs in them
    _e = np.array([f["base"] + f["along"] * f["length"] * q + np.cross(f["along"], f["face"]) * f["length"] * r for k in range(TWIGS) for f in arrangement(_n, k)[1] for q in (.3, .6, 1.02) for r in (-.4, 0, .4)])
    _t["size"] = round(1.03 * max(2 * abs(_e[:, 0]).max(), _e[:, 2].max()), 3)

# ---------------------------------------------------------------- painting

class Canvas:
    """Color, direction, and shade, painted from the lowest thing to the highest."""
    def __init__(self, w, h, meters):
        self.w, self.h, self.scale = w * SS, h * SS, w * SS / meters
        self.c = np.zeros((self.h, self.w, 3), np.float32); self.a = np.zeros((self.h, self.w), np.float32); self.n = np.zeros((self.h, self.w, 3), np.float32); self.n[..., 2] = 1; self.s = np.ones((self.h, self.w), np.float32)

    def at(self, p):                               # meters, origin at the middle of the lower edge
        p = np.asarray(p, float); return np.stack([p[..., 0] * self.scale + self.w / 2, self.h - 1 - p[..., 1] * self.scale - self.h * .012], -1)

    def shade(self, mask, soft, amount):           # what lies on top darkens what lies under it
        r = int(soft * 3) | 1; self.s *= 1 - amount * cv2.GaussianBlur(mask, (r, r), 0)

    def put(self, mask, color, normal, box=None):
        y0, y1, x0, x1 = box or (0, self.h, 0, self.w); m = mask[..., None]
        self.c[y0:y1, x0:x1] = self.c[y0:y1, x0:x1] * (1 - m) + color * m; self.n[y0:y1, x0:x1] = self.n[y0:y1, x0:x1] * (1 - m) + normal * m
        self.a[y0:y1, x0:x1] = np.maximum(self.a[y0:y1, x0:x1], mask); self.s[y0:y1, x0:x1] = self.s[y0:y1, x0:x1] * (1 - mask) + mask

    def poly(self, pts, color, normal):
        q = np.round(pts * 16).astype(np.int32); lo = np.maximum(np.floor(pts.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(pts.max(0)).astype(int) + 2, [self.w, self.h])
        if (hi <= lo).any(): return
        m = np.zeros((hi[1] - lo[1], hi[0] - lo[0]), np.uint8); cv2.fillConvexPoly(m, q - lo.astype(np.int32) * 16, 255, cv2.LINE_AA, 4)
        self.put(m.astype(np.float32) / 255, np.asarray(color, np.float32), np.asarray(normal, np.float32), (lo[1], hi[1], lo[0], hi[0]))

    def stem(self, pts, r0, r1, color):
        pts = np.asarray(pts, float); q = self.at(pts); t = unit(np.gradient(q, axis=0)); side = np.stack([-t[:, 1], t[:, 0]], 1); r = np.linspace(r0, r1, len(q)) * self.scale
        for i in range(len(q) - 1):
            for lo, hi, nx in ((-1, -.3, -.7), (-.3, .3, 0), (.3, 1, .7)):
                self.poly(np.array([q[i] + side[i] * r[i] * lo, q[i] + side[i] * r[i] * hi, q[i + 1] + side[i + 1] * r[i + 1] * hi, q[i + 1] + side[i + 1] * r[i + 1] * lo]), color * (1 - .12 * abs(nx)), (side[i][0] * nx, -side[i][1] * nx, .7))

    def done(self):
        f = lambda x: cv2.resize(x, (self.w // SS, self.h // SS), interpolation=cv2.INTER_AREA); a = f(self.a); w = np.maximum(a, 1e-4)[..., None]
        c, n, s = f(self.c * self.a[..., None]) / w, f(self.n * self.a[..., None]) / w, f(self.s * self.a) / w[..., 0]
        far = ndimage.distance_transform_edt(a < .3, return_distances=False, return_indices=True); c, n, s = c[tuple(far)], unit(n[tuple(far)] + [0, 0, 1e-6]), s[tuple(far)]      # color goes on past the outline, so edges never turn dark
        return np.dstack([c, a]), np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, s])


def smooth(pts, n=6):
    """A curve through the points that stays sharp at the tips of lobes."""
    p = np.asarray(pts, float); out = []
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]; before, after = p[max(i - 1, 0)], p[min(i + 2, len(p) - 1)]; ta, tb = (b - before) * .32, (after - a) * .32
        for q, t in ((a, ta), (b, tb)):
            pass
        turn = lambda u, v: np.dot(unit(u), unit(v)) if np.linalg.norm(u) * np.linalg.norm(v) > 0 else 1
        if turn(a - before, b - a) < .25: ta = (b - a) * .32
        if turn(b - a, after - b) < .25: tb = (b - a) * .32
        for t in np.arange(n) / n: h = (2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2); out.append(h[0] * a + h[1] * ta * 2 + h[2] * b + h[3] * tb * 2)
    return np.array(out + [p[-1]])


def paint_leaf(kind, k, px=768):
    """One leaf seen from above, tip up: color, outline, and direction. Square, one leaf length plus a margin."""
    s = LEAF[kind]; rng = np.random.default_rng(50 + k + sum(map(ord, kind))); H = smooth(s["half"]); wob = lambda: 1 + .05 * np.sin(H[:, 1] * rng.uniform(5, 9) + rng.random() * 6)
    def edge(h):
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; m = np.arange(0, d[-1], .008); q = np.stack([np.interp(m, d, h[:, a]) for a in (0, 1)], 1); t = unit(np.gradient(q, axis=0)); saw = (m * (26 if s["teeth"] > .01 else 34)) % 1 * s["teeth"] * np.clip(m * 8, 0, 1) * np.clip((d[-1] - m) * 6, 0, 1); return q + np.stack([t[:, 1], -t[:, 0]], 1) * saw[:, None]
    right, left = edge(H * np.stack([wob(), np.ones(len(H))], 1)), edge(H * np.stack([wob() * rng.uniform(.93, 1.06), np.ones(len(H))], 1)); left = left * [-1, 1]
    scale = px / 1.10; at = lambda p: np.stack([(np.asarray(p)[..., 0] + .55) * scale + 0 * scale, px - (np.asarray(p)[..., 1] + .05) * scale], -1); wide = max(abs(np.r_[right, left][:, 0]))
    if wide > .53: right, left = right * [.53 / wide, 1], left * [.53 / wide, 1]
    out = np.zeros((px, px), np.uint8); cv2.fillPoly(out, [np.round(at(np.r_[right, left[::-1]]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    base, vein = lin(s["color"]), lin(s["vein"]); veins = np.zeros((px, px), np.float32)
    def draw(pts, w0, w1):
        q = at(pts)
        for i in range(len(q) - 1): m = np.zeros((px, px), np.uint8); cv2.line(m, tuple(np.round(q[i] * 16).astype(int)), tuple(np.round(q[i + 1] * 16).astype(int)), 255, max(1, int(round((w0 + (w1 - w0) * i / len(q)) * px))), cv2.LINE_AA, 4); np.maximum(veins, m / 255 * (1 - .45 * i / len(q)), out=veins)
    draw(np.array([(0, .02), (0, .3), (0, .6), (0, .97)]), .013, .004); f = .53 / wide if wide > .53 else 1
    for x, y in s["veins"]:
        for sg in (1, -1):
            o = np.array([0, .035 if kind != "red-oak" else y - x * .75]); e = np.array([x * sg * f, y]) * .95; draw(np.array([o, o * .5 + e * .5, e]), .009, .003)
            for u in (.35, .55, .75):
                p = o + (e - o) * u; d = unit(e - o); r = np.array([d[1], -d[0]]); L = .13 * (1 - u * .5)
                for z in (1, -1): draw(np.array([p, p + (d * .7 + r * z * .7) * L]), .004, .002)
    if s["veins"] and kind != "red-oak":
        for u in (.45, .6, .75):
            for sg in (1, -1): draw(np.array([(0, u), (sg * .10 * (1.15 - u) * 2, u + .10)]), .005, .002)
    for i in range(s["sides"]):
        u = .10 + .72 * i / s["sides"]; w = np.interp(u + .16, right[:, 1], right[:, 0]) if True else 0
        for sg in (1, -1): c = .10 if s.get("curved") else .02; draw(np.array([(0, u + (0 if sg > 0 else .02)), (sg * w * .5, u + .085 - c * .2), (sg * w * .92, u + .17 + c)]), .005, .002)
    yy, xx = np.mgrid[0:px, 0:px]; x = (xx / scale) - .55; blotch = cv2.GaussianBlur(rng.normal(size=(px, px)).astype(np.float32), (0, 0), 26) * 26 * 1.6; fine = cv2.GaussianBlur(rng.normal(size=(px, px)).astype(np.float32), (0, 0), 3) * 3
    puff = cv2.GaussianBlur(veins, (0, 0), px * .016); c = base * (1 + .07 * blotch + .035 * fine)[..., None]; c = c * (1 + .16 * (.5 - np.clip(puff * 2.4, 0, 1)))[..., None]; c = c * (1 - .62 * veins[..., None]) + vein * .62 * veins[..., None]
    h = -cv2.GaussianBlur(veins, (0, 0), px * .010) * .030 * px / 2; gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1) / 8; n = np.dstack([-gx + np.sign(x) * .16 + .05 * blotch, gy, np.ones_like(gx)]); n = unit(n)
    return np.clip(c, 0, 1).astype(np.float32), out.astype(np.float32) / 255, n.astype(np.float32)


def stamp(cv, pic, base, along, face, length, tint, dim=1.0):
    """Lays a painted leaf into the picture as it stands in space, seen from the front."""
    c, a, n = pic; px = a.shape[0]; y = unit(np.asarray(along, float)); x = unit(np.cross(y, face)); z = np.cross(x, y); z = -z if z[1] < 0 else z; x = np.cross(y, z)
    x = -x if np.cross(x, y) @ np.array([0, 1, 0]) > 0 else x                                              # to the right in the picture
    flat = lambda v: np.array([v[0], v[2]]); s = length * 1.10; o = np.asarray(base) - y * length * .05 - x * length * .55
    src = np.float32([[0, px], [px, px], [0, 0]]); dst = np.float32([cv.at(flat(o)), cv.at(flat(o + x * s)), cv.at(flat(o + y * s))]); M = cv2.getAffineTransform(src, dst); w = (cv.w, cv.h)
    if abs(np.linalg.det(M[:, :2])) < .02: return
    small = np.sqrt(abs(np.linalg.det(M[:, :2]))); q = max(1, int(.5 / small)) if small < .5 else 1
    if q > 1: c, a, n = (cv2.resize(v, (px // q, px // q), interpolation=cv2.INTER_AREA) for v in (c, a, n)); M = M.copy(); M[:, :2] *= q
    A = cv2.warpAffine(a, M, w, flags=cv2.INTER_LINEAR); C = cv2.warpAffine(c, M, w, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); N = cv2.warpAffine(n, M, w, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    R = np.stack([x, y, unit(np.cross(y, x))], 1); W = N @ R.T.astype(np.float32); W = np.dstack([W[..., 0], W[..., 2], np.abs(W[..., 1])]); cv.shade(A, cv.scale * .022, .42); cv.put(A, np.clip(C * tint * dim, 0, 1).astype(np.float32), W)


def paint_twig(kind, k, w, h, pics):
    t = TWIG[kind]; cv = Canvas(w, h, t["size"]); line, leaves = arrangement(kind, k); flat = line[:, [0, 2]]; dense = np.stack([np.interp(np.linspace(0, 6, 25), np.arange(7), flat[:, a]) for a in (0, 1)], 1)
    order = sorted(leaves, key=lambda f: f["base"][1] + .5 * f["along"][1] * f["length"]); half = len(order) // 2
    for i, f in enumerate(order):
        if i == half: cv.stem(dense, .0022, .0011, lin(t["stem"]))
        cv.stem(np.array([f["start"], f["base"]])[:, [0, 2]], .0011, .0009, lin(LEAF[kind]["stalk"]))
        stamp(cv, pics[(kind, f["look"])], f["base"], f["along"], f["face"], f["length"], f["tint"], .90 + .10 * i / len(order))
    return cv.done()


# ---------------------------------------------------------------- needles and fronds

def needle(cv, p, d, L, w, color, lift, rng, tip=None):
    """One needle: a thin blade with a light groove, turned a little to the light."""
    d = unit(np.asarray(d, float)); s = np.array([-d[1], d[0]]); a, b, c = cv.at(p), cv.at(np.asarray(p) + d * L * .72), cv.at(np.asarray(p) + d * L); sx = np.array([s[0], -s[1]]) * w * cv.scale / 2
    n = np.array([d[0] * lift + s[0] * .35 * rng.normal(), d[1] * lift + s[1] * .35 * rng.normal(), 1.0]); cv.poly(np.array([a - sx * .7, a + sx * .7, b + sx, c, b - sx]), color, unit(n))


def shoot(cv, pts, length, spacing, angle, needles, color, rng, wood, fresh=0.0, fresh_color=None, w=.0017, r=.0009, both=True, curl=0.0):
    """A thin shoot with needles along it. fresh: length at its end that grew this spring."""
    pts = np.asarray(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; total = d[-1]; cv.stem(pts, r, r * .6, wood)
    at = np.arange(spacing, total + spacing * .5, spacing)
    for m in at:
        p = np.array([np.interp(m, d, pts[:, a]) for a in (0, 1)]); q = np.array([np.interp(min(m + .004, total), d, pts[:, a]) for a in (0, 1)]) - np.array([np.interp(max(m - .004, 0), d, pts[:, a]) for a in (0, 1)]); t = unit(q); new = m > total - fresh
        for sg in ((1, -1) if both else (rng.choice([-1, 1]),)):
            end = np.clip((total - m) / .01, 0, 1); a = np.radians(rng.normal(angle * (.45 + .55 * end), 7)) * sg; v = np.array([t[0] * np.cos(a) - t[1] * np.sin(a), t[0] * np.sin(a) + t[1] * np.cos(a)]) + [0, curl]
            c = color * np.exp(rng.normal(0, .15)) * np.exp(rng.normal(0, .04, 3))
            if new: k = np.clip((m - (total - fresh)) / max(fresh, 1e-6) * 1.6 + .35, 0, 1); c = c * (1 - k) + fresh_color * np.exp(rng.normal(0, .08)) * k
            L = length * rng.uniform(.72, 1.1) * (1 - .35 * (m < .01)) * (.75 if new else 1); needle(cv, p, v, L, w, c, .25, rng)


def curve(p, a, L, bend, n=9):
    """From p, L long, starting at angle a (0 is up), bending on its way."""
    t = np.linspace(0, 1, n); g = a + bend * t; return np.asarray(p) + np.r_[[[0, 0]], np.cumsum(np.stack([np.sin(g), np.cos(g)], 1)[:-1] * L / (n - 1), 0)]


def hemlock(cv, k):
    rng = np.random.default_rng(300 + k); green, new, wood = lin("#3b5930"), lin("#7f9a4a"), lin("#7d6248"); L = .335; main = curve((0, .003), rng.normal(0, .05), L, rng.normal(0, .22), 24); parts = []; n = 17 + k; long = rng.uniform(.55, 1.18, n)
    for j in range(n):                                               # long lace, wide near the foot and thin toward the end, never even
        u = .04 + .92 * (j + rng.uniform(-.25, .25)) / n; u = max(u, .03); p = main[int(u * 23)]; sg = 1 if j % 2 else -1; parts.append((p, np.radians(rng.normal(52 - 14 * u, 6)) * sg, L * .55 * np.interp(u, [0, .10, .30, .65, 1], [.50, .92, .90, .46, .10]) * long[j], sg))
    for p, a, reach, sg in parts:
        side = curve(p, a, reach, -.30 * sg + rng.normal(0, .14), 14); m = int(reach / .021)
        for i in range(m):                                           # small shoots on the side shoots
            u = .20 + .68 * (i + rng.uniform(0, .5)) / max(m, 1); q = side[int(u * 13)]; s2 = 1 if i % 2 else -1; r2 = reach * .40 * (1 - u * .75) * rng.uniform(.45, 1.2)
            if r2 > .009: shoot(cv, curve(q, a + np.radians(43) * s2, r2, -.25 * s2, 6), .0105, .0023, 66, 2, green * rng.uniform(.82, 1.12), rng, wood, min(.008, r2 * .4) * (rng.random() < .35), new)
        shoot(cv, side, .0118, .0023, 68, 2, green * rng.uniform(.88, 1.15), rng, wood, min(.012, reach * .3) * (rng.random() < .75), new, r=.0011)
    shoot(cv, main, .0125, .0024, 68, 2, green, rng, wood, .014, new, r=.0016); soft(cv); return cv.done()


def soft(cv):
    """Shade between the needles: where many lie close together, less light gets in."""
    m = cv2.GaussianBlur(cv.a, (0, 0), cv.scale * .008); cv.s = np.clip(cv.s * (1.18 - .42 * m), 0, 1)


def spruce(cv, k):
    """A branchlet that hangs from a big branch. The picture shows it standing on its head."""
    rng = np.random.default_rng(340 + k); green, new, wood = lin("#3d5b34"), lin("#93ae50"), lin("#8a6242"); L = .49; main = curve((0, .003), 0, L, rng.normal(0, .15), 26); parts = []
    for j in range(11): u = np.clip(.04 + .84 * (j + rng.uniform(-.4, .4)) / 11, .03, .9); sg = 1 if rng.random() < (.75 if j % 2 else .25) else -1; parts.append((main[int(u * 25)], np.radians(rng.normal(30, 8)) * sg, L * .40 * np.interp(u, [0, .2, .6, 1], [.7, 1, .7, .22]) * rng.uniform(.45, 1.15), sg))
    def full(pts, fresh, r):
        for w, dim in ((44, .72), (62, .88), (30, 1.08)): shoot(cv, pts, .0165, .0031, w, 2, green * dim, rng, wood, fresh, new * (dim * .5 + .5), w=.0016, r=r)
    for p, a, reach, sg in parts: full(curve(p, a, reach, -.45 * sg, 12), .022, .0015)
    full(main, .03, .0022); soft(cv); return cv.done()


def pine(cv, k):
    rng = np.random.default_rng(380 + k); green, wood, candle = lin("#55763f"), lin("#7a6a50"), lin("#b9b377"); L = .23; main = curve((0, .003), 0, L, rng.normal(0, .2), 20); ends = [main]
    for j in range(4): sg = 1 if j % 2 else -1; ends.insert(0, curve(main[7 + j * 3], np.radians(rng.normal(44, 8)) * sg, L * rng.uniform(.36, .5), -.4 * sg, 12))
    for e in ends: cv.stem(e, .0028, .0018, wood)
    for e in ends:
        n = len(e); total = np.linalg.norm(np.diff(e, axis=0), axis=1).sum()
        for m in np.sort(rng.random(int(total * 520))):
            if m < .30: continue
            i = min(int(m * (n - 1)), n - 2); p = e[i] + (e[i + 1] - e[i]) * (m * (n - 1) - i); t = unit(e[i + 1] - e[i]); a0 = rng.normal(0, 40)
            for _ in range(4): a = np.radians(a0 + rng.normal(0, 7)); v = np.array([t[0] * np.cos(a) - t[1] * np.sin(a), t[0] * np.sin(a) + t[1] * np.cos(a)]); needle(cv, p, v, rng.uniform(.070, .098), .0012, green * np.exp(rng.normal(0, .17)) * [1, 1, rng.uniform(.95, 1.35)], .3, rng)
        cv.stem(curve(e[-1], np.arctan2(*(e[-1] - e[-3])), rng.uniform(.035, .06), 0, 5), .0032, .0016, candle)       # this spring's candles
    soft(cv); return cv.done()


def fern(cv, k):
    rng = np.random.default_rng(420 + k); green, light = lin("#567f35"), lin("#8fb04e"); L = .77; main = curve((0, .004), 0, L, rng.normal(0, .08), 60); n = 27
    for j in range(n):
        u = .20 + .79 * j / n; q = main[int(u * 59)]; reach = .138 * np.interp(u, [.2, .32, .5, .75, .92, 1], [.45, .85, 1, .72, .30, .07]) * rng.uniform(.93, 1.05); w = .0235 * np.interp(u, [.2, .5, 1], [.9, 1, .35])
        for sg in (1, -1):
            a = np.radians(76 - 30 * u + rng.normal(0, 3)) * sg; line = curve(q, a, reach, -.28 * sg, 16); m = max(4, int(reach / .0068)); c = (green * (1 - .4 * u) + light * .4 * u) * np.exp(rng.normal(0, .06))
            for i in range(m, -1, -1):                                    # lobes along each leaflet
                v = (i + .3) / (m + 1); p = line[min(int(v * 15), 14)]; t = unit(line[min(int(v * 15) + 1, 15)] - line[min(int(v * 15), 14)]); s = np.array([-t[1], t[0]]); wl = w / 2 * (1 - v ** 2.2) + .0016
                for z in (1, -1):
                    pts = np.array([p - t * .0028, p + s * z * wl * .75 - t * .0016, p + s * z * wl + t * .0022, p + s * z * wl * .7 + t * .0042, p + t * .0040]); cv.poly(cv.at(pts), c * rng.uniform(.9, 1.1), unit(np.array([s[0] * z * -.25, s[1] * z * -.25, 1])))
            cv.stem(line, .0006, .0003, light)
    cv.stem(main, .0030, .0010, lin("#8b9350")); soft(cv); return cv.done()


def bloom(cv, k):
    """A flowering dogwood in May: four white bracts with a notch around a small green button."""
    rng = np.random.default_rng(460 + k); white = lin("#efeee2")
    for j in range(4):
        a = j * np.pi / 2 + .3 + rng.normal(0, .06); d = np.array([np.sin(a), np.cos(a)]); s = np.array([d[1], -d[0]]); L = .040 * rng.uniform(.92, 1.06); W = .034; o = np.array([0, .046])
        for side in (-1, 1):
            half = [(0, 0), (.16, .10), (.42, .42), (.50, .68), (.40, .92), (.16, 1.0), (0, .90)]; pts = np.array([o + d * y * L + s * x * W * side for x, y in half]); cv.poly(cv.at(pts), white * (.94 + .04 * side), unit(np.array([d[0] * .25 + s[0] * side * .3, d[1] * .25 + s[1] * side * .3, 1])))
        for x, y in ((0, .9), (.2, .72), (-.2, .72)): cv.stem(np.array([o, o + d * L * y * .6 + s * x * W * .7, o + d * L * y + s * x * W]), .0003, .0002, white * [.86, .88, .74])
        cv.poly(cv.at(np.array([o + d * L * .90 + s * W * .09, o + d * L * .985 + s * W * .13, o + d * L * .985 - s * W * .13, o + d * L * .90 - s * W * .09])), lin("#cbb59a"), (0, 0, 1))
    for _ in range(22): p = np.array([0, .046]) + rng.normal(0, .0026, 2); cv.poly(cv.at(np.array([p + np.array([np.cos(q), np.sin(q)]) * .0016 for q in np.arange(6) / 6 * 6.28])), lin("#a8ab4a") * rng.uniform(.8, 1.2), (rng.normal(0, .4), rng.normal(0, .4), 1))
    return cv.done()


# ---------------------------------------------------------------- the picture

def plan():
    """Where everything goes: name -> x, y, width, height in units from the lower left, and its size in meters."""
    todo = [(f"{n}-{k}", 3 if n == "spruce" else 4, 4, w, h) for n, (c, w, h) in SPRAY.items() if n != "fern" for k in range(c)] + [(f"fern-{k}", 2, 4, SPRAY["fern"][1], SPRAY["fern"][2]) for k in range(2)]
    todo += [(f"{n}-twig-{k}", 2, 2, t["size"], t["size"]) for n, t in TWIG.items() for k in range(TWIGS)] + [(f"{n}-leaf-{k}", 1, 1, 1.10, 1.10) for n in LEAF for k in range(2)] + [("bloom-0", 1, 1, .092, .092)]
    used = np.zeros((GRID, GRID), bool); out = {}
    for name, w, h, mw, mh in todo:
        y, x = next((y, x) for y in range(GRID - h + 1) for x in range(GRID - w + 1) if not used[y:y + h, x:x + w].any()); used[y:y + h, x:x + w] = True; out[name] = [x, y, w, h, mw, mh]
    return out


def uv(cell, x, y):
    """Place in the picture for a spot x, y in meters (or leaf lengths) from the middle of the lower edge of a cell."""
    cx, cy, w, h, mw, mh = cell; pad = 5 / UNIT; return np.stack([(cx + pad + (np.asarray(x) / mw + .5) * (w - 2 * pad)) / GRID, (cy + pad + (np.asarray(y) / mh) * (h - 2 * pad)) / GRID], -1)


def paint(job):
    name, (x, y, w, h, mw, mh) = job; px, py = w * UNIT - 10, h * UNIT - 10; kind, k = name.rsplit("-", 1); k = int(k); cv2.setNumThreads(1)
    if kind.endswith("-twig"): return paint_twig(kind[:-5], k, px, py, {(kind[:-5], q): paint_leaf(kind[:-5], q) for q in range(2)})
    if kind.endswith("-leaf"):
        c, a, n = paint_leaf(kind[:-5], k); f = lambda v: cv2.resize(v, (px, py), interpolation=cv2.INTER_AREA); A = f(a); far = ndimage.distance_transform_edt(A < .3, return_distances=False, return_indices=True); w2 = np.maximum(A, 1e-4)[..., None]
        return np.dstack([(f(c * a[..., None]) / w2)[tuple(far)], A]), np.dstack([unit(f(n * a[..., None]) / w2 + [0, 0, 1e-6])[tuple(far)][..., :2] * .5 + .5, np.ones_like(A)])
    return {"hemlock": hemlock, "spruce": spruce, "pine": pine, "fern": fern, "bloom": bloom}[kind](Canvas(px, py, mw), k)


def main():
    cells = plan(); size = UNIT * GRID; color, shape = np.zeros((size, size, 4), np.float32), np.full((size, size, 3), .5, np.float32); color[..., :3] = lin("#567f35"); shape[..., 2] = 1
    with Pool(4) as pool: painted = pool.map(paint, cells.items(), chunksize=2)
    for (x, y, w, h, *_), (C, S) in zip(cells.values(), painted):
        C, S = (np.pad(v, ((5, 5), (5, 5), (0, 0)), mode="edge") for v in (C, S)); C[:5, :, 3] = C[-5:, :, 3] = 0; C[:, :5, 3] = C[:, -5:, 3] = 0
        r0, c0 = size - (y + h) * UNIT, x * UNIT; color[r0:r0 + h * UNIT, c0:c0 + w * UNIT], shape[r0:r0 + h * UNIT, c0:c0 + w * UNIT] = C, S
    out = ROOT / "build/plants/leaves-trees"; out.mkdir(parents=True, exist_ok=True); c = np.clip(color[..., :3], 0, 1); s = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); b = lambda v: np.clip(v * 255 + .5, 0, 255).astype(np.uint8)
    cv2.imwrite(str(out / "leaves.png"), b(np.dstack([s[..., ::-1], color[..., 3]]))); cv2.imwrite(str(out / "leaves-shape.png"), b(shape[..., ::-1])); (out / "cells.json").write_text(json.dumps(cells)); print(len(cells), "pictures")


if __name__ == "__main__": main()
