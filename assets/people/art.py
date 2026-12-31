"""Small original pictures that are printed on shirts. Drawn by code, large and then made smaller, so their edges are smooth. No brands, no words."""
import cv2, numpy as np

BIG = 1536


def rgb(c): c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


class Page:
    def __init__(self): self.c = np.zeros((BIG, BIG, 3), np.uint8); self.a = np.zeros((BIG, BIG), np.uint8); self.y, self.x = (np.mgrid[0:BIG, 0:BIG] + 0.5) / BIG
    def fill(self, mask, color, cut=None):
        m = mask if cut is None else mask & cut; self.c[m] = rgb(color); self.a[m] = 255; return m
    def poly(self, pts): m = np.zeros((BIG, BIG), np.uint8); cv2.fillPoly(m, [(np.array(pts) * BIG).astype(np.int32)], 1); return m > 0
    def disc(self, x, y, r, tall=1.0): return ((self.x - x) ** 2 + ((self.y - y) / tall) ** 2) < r * r


def sunset(p, c):
    sun = p.disc(0.5, 0.45, 0.36); y = p.y
    for i in range(6): p.fill(sun & (y > 0.09 + i * 0.12) & (y <= 0.09 + (i + 1) * 0.12), c[min(i // 2, 2)])
    for i in range(5): m = sun & (np.abs(y - (0.44 + i * 0.075)) < 0.006 + 0.0035 * i); p.a[m] = 0
    p.fill(p.poly([(0.06, 0.86), (0.24, 0.56), (0.33, 0.68), (0.47, 0.45), (0.62, 0.67), (0.72, 0.57), (0.94, 0.86)]), c[3]); p.fill(p.poly([(0.47, 0.45), (0.41, 0.55), (0.45, 0.53), (0.48, 0.57), (0.51, 0.53), (0.545, 0.56)]), c[4])


def planet(p, c):
    ball = p.disc(0.5, 0.5, 0.27); d = np.hypot((p.x - 0.5) * 0.94 + (p.y - 0.5) * 0.34, ((p.y - 0.5) * 0.94 - (p.x - 0.5) * 0.34) / 0.26); ring = (d < 0.46) & (d > 0.35); front = (p.y - 0.5) * 0.94 - (p.x - 0.5) * 0.34 > 0; p.fill(ring & ~front, c[1]); p.fill(ball, c[0])
    for y, h, k in ((0.36, 0.035, 2), (0.47, 0.022, 3), (0.60, 0.045, 2)): p.fill(ball & (np.abs(p.y - y - 0.18 * (p.x - 0.5) + 0.012 * np.sin(p.x * 30)) < h), c[k])
    p.fill(ring & front, c[1])
    for x, y, r in ((0.14, 0.2, 0.030), (0.84, 0.16, 0.022), (0.9, 0.76, 0.034), (0.2, 0.84, 0.020), (0.68, 0.08, 0.014)): u, v = np.abs(p.x - x), np.abs(p.y - y); p.fill(np.sqrt(u) + np.sqrt(v) < np.sqrt(r * 1.6), c[4])


def wave(p, c):
    disc = p.disc(0.5, 0.5, 0.44); p.fill(disc, c[0]); p.fill(p.disc(0.66, 0.32, 0.12), c[1])
    for i, k in enumerate((2, 3, 4, 2)): p.fill(disc & (p.y > 0.44 + i * 0.125 + 0.045 * np.sin(p.x * 13 + i * 1.7) + 0.025 * np.sin(p.x * 27 + i)), c[k])


def ghost(p, c):      # a little creature from an old video game that never was
    rows = ["..######..", ".########.", "##oo##oo##", "##o.##o.##", "##oo##oo##", "##########", "###.##.###", "####..####", "##########", "##.####.##", "#...##...#"]; w = 0.082
    for j, r in enumerate(rows):
        for i, q in enumerate(r):
            m = (p.x > 0.09 + i * w) & (p.x <= 0.09 + (i + 1) * w) & (p.y > 0.05 + j * w) & (p.y <= 0.05 + (j + 1) * w)
            if q == "#": p.fill(m, c[0] if j < 5 else c[1])
            elif 1 < j < 5 and q == "o": p.fill(m, c[2])
            elif 1 < j < 8 and 1 < i < 8: p.fill(m, c[3])


def bolt(p, c):
    for dx, k in ((0.07, 2), (0.035, 1), (0, 0)): p.fill(p.poly([(x + dx, y + dx * 0.6) for x, y in ((0.55, 0.04), (0.20, 0.52), (0.43, 0.52), (0.34, 0.92), (0.72, 0.38), (0.49, 0.38), (0.62, 0.04))]), c[k])


def flower(p, c):
    for i in range(7): a = i / 7 * 2 * np.pi; p.fill(p.disc(0.5 + 0.25 * np.sin(a), 0.5 - 0.25 * np.cos(a), 0.165), c[0])
    p.fill(p.disc(0.5, 0.5, 0.185), c[1])
    for x in (0.435, 0.565): p.fill(p.disc(x, 0.46, 0.022, 1.6), c[2])
    r = np.hypot(p.x - 0.5, p.y - 0.49); p.fill((np.abs(r - 0.10) < 0.012) & (p.y > 0.53), c[2])


def mountains(p, c):
    disc = p.disc(0.5, 0.5, 0.43); p.fill(disc, c[0]); p.fill(p.disc(0.35, 0.30, 0.07), c[4]); p.fill(p.poly([(0, 0.78), (0.3, 0.38), (0.45, 0.58), (0.66, 0.28), (1, 0.8)]), c[1], disc); p.fill(p.poly([(0.66, 0.28), (0.57, 0.42), (0.63, 0.40), (0.67, 0.45), (0.71, 0.39), (0.75, 0.42)]), c[4]); p.fill(p.y > 0.70 + 0.02 * np.sin(p.x * 9), c[2], disc)
    for x, h in ((0.17, 0.20), (0.27, 0.27), (0.38, 0.19), (0.62, 0.18), (0.73, 0.28), (0.84, 0.2)):
        for i in range(3): y = 0.82 - h + i * h * 0.27; w = 0.030 + 0.014 * i; p.fill(p.poly([(x, y), (x - w, y + h * 0.42), (x + w, y + h * 0.42)]), c[3], disc)


def mushroom(p, c):
    def one(x, y, s):
        p.fill(p.poly([(x - 0.07 * s, y), (x + 0.07 * s, y), (x + 0.10 * s, y + 0.36 * s), (x - 0.10 * s, y + 0.36 * s)]), c[2]); cap = p.disc(x, y + 0.04 * s, 0.27 * s, 0.95) & (p.y < y + 0.05 * s); p.fill(cap, c[0]); p.fill(p.disc(x, y + 0.05 * s, 0.27 * s, 0.16), c[1])
        for u, v, r in ((-0.13, -0.08, 0.045), (0.03, -0.15, 0.055), (0.15, -0.05, 0.038), (-0.02, -0.03, 0.028)): p.fill(p.disc(x + u * s, y + v * s, r * s) & cap, c[2])
    one(0.70, 0.52, 0.72); one(0.38, 0.38, 1.12); p.fill((p.disc(0.5, 0.86, 0.40, 0.16)), c[3])


ART = {"sunset": (sunset, ["#f4c95d", "#ee8a4a", "#d9566b", "#3a3560", "#f3ead9"]), "planet": (planet, ["#ef8f5a", "#f3ddb0", "#d9665a", "#f7c27a", "#f7f1e3"]), "wave": (wave, ["#f2e3c2", "#ec7a54", "#2f6f8f", "#5fb0b7", "#1f4a68"]), "ghost": (ghost, ["#7ee0c0", "#4db5a8", "#fbf7ee", "#22263a"]), "bolt": (bolt, ["#f9d34c", "#ee7a3f", "#c93f5a"]), "flower": (flower, ["#fbf4e4", "#f3bd3e", "#4a3526"]), "mountains": (mountains, ["#f0c98a", "#58708c", "#7fa07a", "#2c4a44", "#f7f1e3"]), "mushroom": (mushroom, ["#d2553f", "#f0cfa8", "#f7ecd6", "#7c9a63"])}


def picture(name, colors=None, size=512):
    """Color and how much of it covers the cloth, both from 0 to 1."""
    f, c = ART[name]; p = Page(); f(p, colors or c); a = p.a.astype(np.float32) / 255; c = cv2.resize(p.c.astype(np.float32) / 255 * a[..., None], (size, size), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA); return (c / np.maximum(a, 1e-3)[..., None]) ** 2.2 if False else c / np.maximum(a, 1e-3)[..., None], a


if __name__ == "__main__":
    import sys
    cv2.imwrite(sys.argv[1], np.hstack([(((lambda c, a: c * a[..., None] + 0.45 * (1 - a[..., None]))(*picture(n, size=256))) * 255).astype(np.uint8)[..., ::-1] for n in ART]))
