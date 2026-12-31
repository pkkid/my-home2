"""The cloths of the great room, all drawn here: smooth cream performance cloth, the armchair's small diamonds, sage chenille, the leaf print and the flower
print of two pillows, plain white cotton with a small rib, and the brushed green throw.
uv run -q --with numpy --with scipy --with pillow materials/fabric-suede-cream/make.py"""
import pathlib, json, math, random, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, zoom
M = pathlib.Path(__file__).resolve().parents[1]; N = 1024
def noise(s, k, n=N): a = gaussian_filter(np.random.default_rng(k).normal(size=(n, n)), s, mode="wrap"); return a / a.std()
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
def out(mid, c, h, size, depth, rough=.9, strength=1.0, **kw):
    d = M / mid; d.mkdir(exist_ok=True); n = h.shape[0]; px = size / n; h = h * depth; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / px; q = np.dstack([-gx, gy, np.ones_like(h)]); q /= np.linalg.norm(q, axis=2, keepdims=True)
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(d / "color.jpg", quality=92, subsampling=0); Image.fromarray(((q * .5 + .5) * 255 + .5).astype(np.uint8)).save(d / "normal.jpg", quality=92, subsampling=0)
    json.dump({**dict(id=mid, source="drawn by materials/fabric-suede-cream/make.py", license="made for this project", files=dict(color="color.jpg", normal="normal.jpg"), size_m=[size, size], roughness=rough, normal_strength=strength, texels_per_m=round(n / size)), **kw}, open(d / "material.json", "w"), indent=2)
def weave(T, k, n=N, soft=.8):
    y, x = np.mgrid[0:n, 0:n] / n * T; i, j = x.astype(int), y.astype(int); a = np.sin((x % 1) * math.pi) ** .6; b = np.sin((y % 1) * math.pi) ** .6; z = np.where((i + j) % 2, a, b); return gaussian_filter(z, soft, mode="wrap") + .10 * noise((0, 9), k, n) + .10 * noise((9, 0), k + 1, n)

def cloths():
    z = weave(256, 1); out("fabric-suede-cream", rgb("#d6cbbd") * (1 + .03 * (z - z.mean()) + .004 * noise(60, 3) + .006 * noise(3, 4))[..., None], z + .15 * noise(2, 5), .22, .00006, .92, .6, sheen=.25, sheen_color="#f2ebe0", sheen_roughness=.5)
    y, x = np.mgrid[0:N, 0:N] / N; r, s = (x + y) * 8 % 1, (x - y) * 8 % 1; line = np.minimum(np.minimum(r, 1 - r), np.minimum(s, 1 - s)); dot = np.maximum(abs(r - .5), abs(s - .5)); m = np.clip((.09 - line) * 30, 0, 1) + np.clip((.13 - dot) * 30, 0, 1); z = weave(256, 11); c = rgb("#c6bca6") * (1 - m[..., None]) + rgb("#dad2c1") * m[..., None]
    out("fabric-diamond-cream", c * (1 + .06 * (z - z.mean()))[..., None], z + 1.2 * gaussian_filter(m, 2, mode="wrap"), .24, .00010)
    y, x = np.mgrid[0:N, 0:N] / N; z = abs(np.sin(y * 64 * math.pi)) ** .7 * (1 + .25 * noise((1, 5), 21)) + .3 * noise(1.5, 22); out("fabric-chenille-sage", rgb("#8f9c7e") * (1 + .10 * (z - z.mean()) + .02 * noise(40, 23))[..., None], z, .20, .00022, .95, .8, sheen=.35, sheen_color="#c2ccae", sheen_roughness=.5)
    z = weave(160, 31); out("fabric-cotton-ivory", rgb("#e0ddd5") * (1 + .05 * (z - z.mean()))[..., None], z, .25, .00012)
    f = noise(2.2, 41) * .6 + noise((2, 7), 42) * .5; rib = sum(noise((26, 90), 43 + k) for k in range(2)); z = f + .8 * rib; out("plush-green-moss", rgb("#45543f") * (1 + .10 * np.tanh(f) + .09 * np.tanh(rib) + .02 * noise(80, 46))[..., None], z, .55, .0011, .95, .8, sheen=.7, sheen_color="#8ea184", sheen_roughness=.4)

def bez(p, n=24):
    a, b, c = (np.array(q, float) for q in p); t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
def leaf(d, at, ang, L, W, col, vein=None, lw=2):
    u, v = np.array([math.cos(ang), math.sin(ang)]), np.array([-math.sin(ang), math.cos(ang)]); t = np.linspace(0, 1, 14); w = W / 2 * np.sin(np.pi * t ** .8) ** .9; at = np.array(at, float); p = [tuple(at + u * L * a + v * b) for a, b in zip(t, w)] + [tuple(at + u * L * a - v * b) for a, b in zip(t[::-1], w[::-1])]; d.polygon(p, fill=col)
    if vein: d.line([tuple(at), tuple(at + u * L * .92)], fill=vein, width=lw)
def wrapped(n, S, ground, draw):
    im = Image.new("RGB", (3 * n * S // 1, 3 * n * S), ground); d = ImageDraw.Draw(im)
    for ox in (0, 1, 2):
        for oy in (0, 1, 2): random.seed(5); draw(d, ox * n * S, oy * n * S, n * S)
    return np.asarray(im.crop((n * S, n * S, 2 * n * S, 2 * n * S)).resize((n, n), Image.LANCZOS), float)

def prints():
    def sprigs(d, ox, oy, n):
        for r in range(4):
            for c in range(4):
                x, y = ox + (c + .5 * (r % 2) + .3 + random.uniform(-.06, .06)) * n / 4, oy + (r + .8) * n / 4; a = -math.pi / 2 + random.uniform(-.5, .5); L = n * .21; e = (x + math.cos(a) * L, y + math.sin(a) * L); col = random.choice(("#3c4144", "#565c5e", "#2f3436")); path = bez([(x, y), ((x + e[0]) / 2 + n * .02 * random.choice((-1, 1)), (y + e[1]) / 2), e]); d.line([tuple(p) for p in path], fill=col, width=max(2, n // 420))
                for k in range(4, 23, 3):
                    for s in (-1, 1): leaf(d, path[k], a + s * .75, n * .042 * (1.15 - k / 40), n * .017, col)
                leaf(d, path[-1], a, n * .04, n * .016, col)
    z = weave(200, 51); c = wrapped(N, 2, "#e4e1d9", sprigs); out("fabric-print-sprigs", c * (1 + .05 * (z - z.mean()))[..., None], z, .27, .00012)
    PAL = ["#3f5f63", "#6b8f8c", "#a7b9ae", "#8a5a62", "#b98f8c", "#4a4c5a", "#7c8a63"]
    def flowers(d, ox, oy, n):
        pts = [(.18, .22), (.62, .12), (.42, .52), (.86, .46), (.14, .74), (.60, .84), (.92, .86)]
        for i in range(190):
            x, y = random.random() * n + ox, random.random() * n + oy; a = random.uniform(0, 6.28); leaf(d, (x, y), a, n * .09, n * .028, random.choice(PAL[:3] + PAL[5:]), "#e2ddd2", 3)
        for i, (x, y) in enumerate(pts):
            R = n * random.uniform(.085, .115); cx, cy = ox + x * n, oy + y * n; k0 = random.random()
            for ring, col in ((1.0, PAL[3 if i % 2 else 0]), (.72, PAL[4 if i % 2 else 1]), (.44, "#e2ddd2")):
                for k in range(9): a = k / 9 * 2 * math.pi + k0 + ring; leaf(d, (cx, cy), a, R * ring, R * ring * .55, col, "#4a4c5a" if ring > .5 else None, 2)
            d.ellipse((cx - R * .14, cy - R * .14, cx + R * .14, cy + R * .14), fill="#5a4a3c")
    z = weave(200, 61); c = wrapped(N, 2, "#d9d3c7", flowers); out("fabric-print-garden", c * (1 + .06 * (z - z.mean()))[..., None], z, .46, .00012)

if __name__ == "__main__": cloths(); prints()
