"""Scrambled egg: soft folds, a little browned in places. Also the plain colors of raw egg.
    uv run -q --with numpy --with pillow --with scipy materials/food-egg-cooked/make.py"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "steel-brushed"))
import make; from make import noise, normal, save
make.SRC = "made for this project (materials/food-egg-cooked/make.py)"
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); S = (512, 512)
if __name__ == "__main__":
    g = noise(S, 26, 26, 3) + 0.5 * noise(S, 9, 9, 4) + 0.2 * noise(S, 3, 3, 5); light = np.clip(0.45 + 0.28 * g, 0, 1)[..., None]; brown = np.clip(noise(S, 30, 22, 8) - 0.9, 0, 1)[..., None] * 0.55
    c = rgb("#d99a2b") * (1 - light) + rgb("#f3cf62") * light; c = c * (1 - brown) + rgb("#a5662a") * brown
    save("food-egg-cooked", {"color": "#ffffff", "roughness": 0.42, "roughness_range": [0.3, 0.6], "normal_strength": 0.7, "size_m": [0.1, 0.1], "texels_per_m": 5120, "about": "Scrambled egg, just set"}, color=c, normal=normal(g, 0.8), roughness=0.45 + 0.1 * noise(S, 7, 7, 9))
    for mid, spec in {"food-egg-raw": {"color": "#eeae2e", "roughness": 0.12, "about": "Beaten egg"}, "food-egg-white-raw": {"color": "#e9dfb8", "roughness": 0.08, "about": "The white of a raw egg on steel"}, "food-egg-yolk": {"color": "#ec9410", "roughness": 0.10, "about": "The yolk of a raw egg"}}.items(): save(mid, spec)
