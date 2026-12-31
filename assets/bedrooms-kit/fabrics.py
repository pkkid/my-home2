"""Cloths of the two bedrooms and the hall bath, drawn by code.

    uv run --with pillow --with numpy --with scipy assets/bedrooms-kit/fabrics.py"""
import json, math, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve().parents[2] / "materials"
to = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4); back = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, .0031308, None) ** (1 / 2.4) - .055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])); mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
def noise(r, n, s): a = nd.gaussian_filter(r.normal(size=(n, n)), s, mode="wrap"); return a / a.std()
def normal(h, k): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def save(mid, about, size, color, height=None, k=1.0, **spec):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {"color": "color.jpg"}; Image.fromarray((np.clip(back(color), 0, 1) * 255 + .5).astype(np.uint8)).save(out / "color.jpg", quality=92)
    if height is not None: Image.fromarray((normal(height, k) * 255 + .5).astype(np.uint8)).save(out / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "about": about, "source": "drawn by assets/bedrooms-kit/fabrics.py", "license": "made for this project", "size_m": [size, size], **spec, "files": files}, indent=2) + "\n"); print(mid)


def quilt():
    """White quilt with stitched double wedding rings, about 23 cm from ring to ring: soft hills between the seams."""
    n = 1536; S = .46; r = np.random.default_rng(3); y, x = np.mgrid[0:n, 0:n] / n * S; p = S / 2; d = np.full((n, n), 9.0); R = p * .5 * math.sqrt(2) * .92
    for i in range(-1, 4):
        for j in range(-1, 4):
            if (i + j) % 1 == 0: q = np.hypot(x - i * p, y - j * p); d = np.minimum(d, np.minimum(np.abs(q - R), np.abs(q - R * .74)))
            a = np.arctan2(y - j * p, x - i * p); q = np.hypot(x - i * p, y - j * p); ray = np.abs(((a / (math.pi / 8)) % 1) - .5) * math.pi / 8 * q; d = np.where((q < R) & (q > R * .74), np.minimum(d, np.abs(ray - 0)), d)
    puff = 1 - np.exp(-d / .0065); wr = noise(r, n, 7) * np.exp(-d / .010); h = 26 * puff + 2.2 * wr + .25 * noise(r, n, 1.0); c = rgb("#e9e9e8") * (.93 + .07 * puff + .012 * noise(r, n, 40))[..., None]
    save("fabric-quilt-white-rings", "White cotton quilt with stitched rings", S, c, h, .42, roughness=.88, sheen=.1, normal_strength=.8)


def satin():
    n = 512; r = np.random.default_rng(4); h = nd.gaussian_filter(r.normal(size=(n, n)), (.6, 9), mode="wrap"); h /= h.std(); c = rgb("#e6a9c0") * (1 + .025 * h + .03 * noise(r, n, 30))[..., None]; save("fabric-satin-pink", "Pink satin of the pillowcases", .12, c, h, .10, roughness=.36, sheen=.25, sheen_color="#f7dbe6", sheen_roughness=.3, normal_strength=.5)


def leopard():
    """Pink plush with small darker leopard spots pressed into it."""
    n = 1536; S = .5; r = np.random.default_rng(6); pts = []
    while len(pts) < 330:
        q = r.uniform(0, 1, 2)
        if all(np.hypot(*(np.abs(q - o) - np.round(np.abs(q - o)))) > .040 for o in pts): pts.append(q)
    y, x = np.mgrid[0:n, 0:n] / n; warp = noise(r, n, 14) * .0035, noise(r, n, 14) * .0035; spot = np.zeros((n, n))
    for i, (a, b) in enumerate(pts):
        dx, dy = (x + warp[0] - a + .5) % 1 - .5, (y + warp[1] - b + .5) % 1 - .5; m = (np.abs(dx) < .03) & (np.abs(dy) < .03); t = r.uniform(0, 6.28); gap = r.uniform(-3, 3); u, v = dx * math.cos(t) + dy * math.sin(t), (-dx * math.sin(t) + dy * math.cos(t)) * r.uniform(1.1, 1.5); q = np.hypot(u, v); an = np.arctan2(v, u); w = np.clip(1.2 - np.abs(q - .0125) / .0042, 0, 1) * (np.cos(an * 2 + gap) > -.75); spot[m] = np.maximum(spot, w)[m]
    spot = nd.gaussian_filter(spot, 1.6, mode="wrap"); f = nd.gaussian_filter(r.normal(size=(n, n)), 1.1, mode="wrap"); f /= f.std(); c = mix(rgb("#ecb0c1"), rgb("#d18aa2"), spot * .9) * (1 + .055 * f + .03 * noise(r, n, 30))[..., None]
    save("plush-pink-leopard", "Pink plush blanket with small spots pressed in", S, c, f * .9 - 3.2 * nd.gaussian_filter(spot, 3, mode="wrap"), .45, roughness=.95, sheen=.5, sheen_color="#f9dbe4", sheen_roughness=.5, normal_strength=.7)


def pile(mid, about, color, sheen, size=.2, amount=.09, coarse=1.6, curl=0.0):
    n = 768; r = np.random.default_rng(len(mid)); f = noise(r, n, coarse); g = noise(r, n, coarse * 4); c = rgb(color) * (1 + amount * f + .05 * g + .03 * noise(r, n, 60))[..., None]; save(mid, about, size, c, f + curl * g, .55, roughness=.95, sheen=.45, sheen_color=sheen, sheen_roughness=.45, normal_strength=.7)


def dog():
    """Cream plush with rosy brown clouds, like tie-dye."""
    n = 768; r = np.random.default_rng(11); f = noise(r, n, 1.3); t = np.clip(.5 + .9 * noise(r, n, 34) + .25 * noise(r, n, 12), 0, 1); c = mix(rgb("#eadfd6"), rgb("#c9988a"), t * .8) * (1 + .06 * f)[..., None]; save("plush-rosy-cloud", "Cream plush with rosy clouds", .3, c, f, .5, roughness=.95, sheen=.45, sheen_color="#f3e6de", sheen_roughness=.45, normal_strength=.7)


def spots():
    n = 768; r = np.random.default_rng(12); f = noise(r, n, 1.3); t = np.clip((noise(r, n, 15) - 1.0) * 6, 0, 1); c = mix(rgb("#ebe7df"), rgb("#1c1a1a"), t) * (1 + .06 * f)[..., None]; save("plush-white-spotted", "White plush with black spots", .22, c, f, .5, roughness=.95, sheen=.4, sheen_color="#f3efe8", sheen_roughness=.45, normal_strength=.7)


def canvas():
    """Heavy natural cotton with a ribbed weave, for the hammock chair."""
    n = 1024; S = .15; r = np.random.default_rng(7); y, x = np.mgrid[0:n, 0:n] / n; kx, ky = 70, 46; a = np.abs(np.sin(x * kx * math.pi)); b = np.abs(np.sin(y * ky * math.pi)); over = (np.floor(x * kx) + np.floor(y * ky)) % 2; h = np.where(over > 0, a * (.6 + .4 * b), b * (.6 + .4 * a)); sl = nd.gaussian_filter(r.normal(size=(n, n)), (1, 40), mode="wrap"); sl /= sl.std(); c = rgb("#d9cbbd") * (.80 + .22 * h + .03 * sl + .02 * noise(r, n, 60))[..., None]
    save("fabric-hammock-natural", "Heavy natural cotton of a hammock chair", S, c, h + .1 * sl, 2.6, roughness=.93, sheen=.15, normal_strength=.7)


def velvet():
    n = 768; r = np.random.default_rng(9); f = noise(r, n, 1.2); g = noise(r, n, 26); c = rgb("#c08d94") * (1 + .035 * f + .07 * g)[..., None]; save("velvet-rose", "Dusty rose velvet", .3, c, f + 2 * g, .16, roughness=.82, sheen=.35, sheen_color="#efc9ce", sheen_roughness=.35, normal_strength=.45)


def mesh():
    """Gray sports mesh with small holes, the middle of the gaming chair."""
    n = 768; S = .06; r = np.random.default_rng(10); y, x = np.mgrid[0:n, 0:n] / n; k = 20; row = np.floor(y * k); fx, fy = (x * k + .5 * (row % 2)) % 1 - .5, (y * k) % 1 - .5; hole = np.clip((.28 - np.hypot(fx, fy)) / .09, 0, 1); f = noise(r, n, 1.4); c = mix(rgb("#a3a1a0"), rgb("#5c5a5a"), hole) * (1 + .05 * f)[..., None]; save("fabric-mesh-gray", "Gray sports mesh", S, c, -6 * hole + .5 * f, .7, roughness=.85, sheen=.1, normal_strength=.7)


def main():
    quilt(); satin(); leopard(); dog(); spots(); canvas(); velvet(); mesh()
    pile("plush-sherpa-cream", "Curly cream sherpa", "#e6e0d5", "#f5f0e6", .12, .10, 5, .5); pile("plush-tan-long", "Long tan plush", "#a98d70", "#d9c4a8", .16, .16, 2.4, .6); pile("plush-brown", "Brown teddy plush", "#8a5836", "#c79a73", .14, .12, 2.0, .4); pile("plush-navy", "Dark blue plush blanket", "#16223c", "#4a628f", .2, .10, 1.6, .5); pile("plush-pink-soft", "Pale pink plush", "#e8b3ae", "#f8ddd8", .16, .08, 1.6, .3)


if __name__ == "__main__": main()
