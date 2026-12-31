"""Stand-in for the framed abstract over the console: weathered olive brown above, a glowing red band, near black teal below, small paper labels without words.
uv run -q --with numpy --with scipy --with pillow python materials/art-great-room-sunset/make.py"""
import pathlib, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
H = pathlib.Path(__file__).parent; W, T = .93, .89; P = 1024; w, h = round(W * P), round(T * P); r = np.random.default_rng(12)
def n(*s): q = gaussian_filter(r.normal(size=(h, w)), s, mode="reflect"); return q / q.std()
rgb = lambda c: (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2
v = np.linspace(0, 1, h)[:, None] + .022 * n(45, 110) + .008 * n(10, 60); keys = [(0, "#6b5a45"), (.10, "#7a6a50"), (.17, "#6f664c"), (.24, "#7d5a42"), (.31, "#94503e"), (.38, "#9a4a36"), (.46, "#7a322c"), (.55, "#4c2429"), (.63, "#2b2429"), (.70, "#1b262b"), (.85, "#141e23"), (1, "#10181c")]
c = np.stack([np.interp(v, [k[0] for k in keys], [rgb(k[1])[i] for k in keys]) for i in range(3)], -1); top = np.clip((.30 - v) / .12, 0, 1); warm = np.exp(-((v - .36) / .09) ** 2)
c *= np.exp(.10 * n(60, 90) + .09 * n(4, 22) + .06 * n(1.2, 3) + top * (.22 * n(9, 40) + .16 * n(2.5, 5)) + warm * .14 * n(25, 60))[..., None]; spots = np.clip(n(3.5, 5) - 2.0, 0, 1) * top; c = c * (1 - .55 * spots[..., None])
yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
line = np.exp(-((yy - .155 - .012 * xx - .003 * n(20, 90)) / .0016) ** 2) * np.clip(.55 + .3 * n(4, 20), 0, 1); c = c * (1 - .55 * line[..., None]) + .55 * line[..., None] * rgb("#c9b795")
for i in range(26):                                        # a row of small worn marks under the line
    x, y = .08 + i * .034 + r.normal(0, .003), .188 + r.normal(0, .003); m = np.exp(-(np.maximum(abs(xx - x) / .009, abs(yy - y) / .0075)) ** 6) * np.clip(.35 + .3 * n(3, 3), 0, 1) * r.uniform(.2, .8); c = c * (1 - .5 * m[..., None]) + .5 * m[..., None] * rgb("#3a3026" if i % 3 else "#a99878")
for x, y, a, b, s in ((.29, .38, .062, .092, .75), (.21, .50, .096, .050, 1), (.35, .57, .100, .048, 1), (.65, .37, .092, .046, .42), (.88, .45, .052, .090, .7), (.81, .61, .096, .046, .95)):
    d = np.maximum(abs(xx - x) - a / 2, abs(yy - y) - b / 2) + .0012 * n(3, 3); m = np.clip(-d / .0015, 0, 1) * s; e = np.exp(-(d / .003) ** 2) * .35 * s; p = rgb("#c3ae86") * np.exp(.10 * n(8, 8) + .05 * n(1, 4))[..., None]; c = c * (1 - e[..., None]); c = c * (1 - m[..., None]) + p * m[..., None]
    inner = np.exp(-((np.maximum(abs(xx - x) - a / 2 + .009, abs(yy - y) - b / 2 + .009)) / .0009) ** 2) * m * .35; c = c * (1 - inner[..., None])
Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(H / "color.jpg", quality=93, subsampling=0); json.dump(dict(id=H.name, color="#ffffff", roughness=.6, metallic=0, size_m=[W, T], texels_per_m=P, files=dict(color="color.jpg"), source="drawn by make.py as a stand-in for the real print", license="made for this project"), open(H / "material.json", "w"), indent=2)
