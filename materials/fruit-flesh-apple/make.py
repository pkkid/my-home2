"""The inside of the fruit that visitors eat: apple, banana, and a peeled orange. Drawn by code. Shapes: web/src/housework/fruit.ts.
    uv run -q --with numpy --with pillow --with scipy materials/fruit-flesh-apple/make.py"""
import importlib.util, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
src = (ROOT / "banana-skin/make.py").read_text().split("\nbanana(); cane()")[0]; g = {"__file__": str(ROOT / "banana-skin/make.py")}; exec(compile(src, "kit", "exec"), g)
rgb, mix, noise, normal = g["rgb"], g["mix"], g["noise"], g["normal"]; N = 512; one = np.ones((N, N, 3)); U = np.linspace(0, 1, N)[None].repeat(N, 0); V = U.T
def save(mid, spec, *a): g["save"](mid, {"source": "drawn by materials/fruit-flesh-apple/make.py", **spec}, *a)
r = np.random.default_rng(3)
# apple: pale and wet, with faint streaks and tiny cells
c = mix(one * rgb("#f3e8c4"), rgb("#e4d194"), 0.35 + 0.22 * noise(r, (N, N), (30, 9))); c = mix(c, rgb("#fbf6e2"), 0.25 * noise(r, (N, N), 2.2)); h = noise(r, (N, N), 2.4) + 0.8 * noise(r, (N, N), (9, 5))
save("fruit-flesh-apple", {"color": "#ffffff", "about": "Bitten apple", "size_m": [0.05, 0.05], "roughness_range": [0.28, 0.5], "normal_strength": 0.7, "texels_per_m": 10240}, c, normal(h, 0.35), 0.4 + 0.08 * noise(r, (N, N), 3))
# banana: long soft strings along u
s = noise(r, (N, N), (4, 70)); c = mix(one * rgb("#efdda6"), rgb("#dfc47e"), 0.30 + 0.25 * s); c = mix(c, rgb("#f8ecc6"), 0.2 * noise(r, (N, N), 5))
save("fruit-flesh-banana", {"color": "#ffffff", "about": "Peeled banana, u along it", "size_m": [0.08, 0.08], "roughness_range": [0.42, 0.65], "normal_strength": 0.5, "texels_per_m": 6400}, c, normal(s, 0.3), 0.52 + 0.07 * noise(r, (N, N), 6))
# orange: one segment, u across it, v from top to bottom: juicy orange under a thin white skin with a few strings
c = mix(one * rgb("#ee8a1d"), rgb("#f6a53a"), 0.4 + 0.3 * noise(r, (N, N), (26, 5))); w = np.clip(0.16 + 0.16 * noise(r, (N, N), (34, 5)) + 0.10 * noise(r, (N, N), (3, 2)), 0, 0.8); edge = np.clip(np.abs(U - 0.5) * 2 - 0.80, 0, 0.2) / 0.2
pole = np.clip(np.abs(V - 0.5) * 2 - 0.84, 0, 0.16) / 0.16; c = mix(c, rgb("#f7e3bd"), np.clip(w + 0.65 * edge + 0.7 * pole, 0, 0.92))
save("fruit-flesh-orange", {"color": "#ffffff", "about": "One segment of a peeled orange", "size_m": [1, 1], "roughness_range": [0.32, 0.6], "normal_strength": 0.5, "texels_per_m": 2048}, c, normal(noise(r, (N, N), (30, 5)) + 0.5 * noise(r, (N, N), 3), 0.25), 0.42 + 0.3 * w)
