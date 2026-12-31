"""Small surfaces of the kitchen things: a reddish block wood, a glossy leaf, green vase glass.
    uv run --with numpy --with pillow --with scipy materials/rug-floral-gray/make_small.py"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "steel-brushed")); import make; from make import noise, normal, save
make.SRC = "made for this project (materials/rug-floral-gray/make_small.py)"
s = (1024, 1024); y, x = np.mgrid[0:1024, 0:1024] / 1024
# Wood: glued strips about 45 mm wide in a 0.36 m picture, grain along u
strip = np.floor(y * 8).astype(int); rng = np.random.default_rng(4); tone = rng.normal(0, 1, 8)[strip]; shift = rng.random(8)[strip]
warp = noise(s, 160, 26, 1) * 0.5 + noise(s, 60, 9, 2) * 0.22; rings = 0.5 + 0.5 * np.sin((y * 8 * 4 + shift * 9 + warp * 1.6) * 2 * np.pi); fiber = noise(s, 40, 0.8, 3); pores = np.clip(noise(s, 9, 0.6, 5) - 1.7, 0, 1); glue = np.abs((y * 8) % 1 - 0.5) > 0.492
t = np.clip(0.52 + 0.13 * tone + 0.16 * (rings ** 2 - 0.4) + 0.06 * fiber + 0.05 * noise(s, 120, 40, 6), 0, 1)[..., None]; c = np.array([0x5e, 0x2c, 0x1a]) / 255 * (1 - t) + np.array([0xa6, 0x5e, 0x38]) / 255 * t; c = c * (1 - 0.35 * pores[..., None]) * np.where(glue, 0.8, 1.0)[..., None]
save("wood-cherry-red", {"color": "#ffffff", "roughness": 0.42, "roughness_range": [0.32, 0.55], "normal_strength": 0.4, "size_m": [0.36, 0.36], "texels_per_m": 2844, "about": "Oiled reddish block wood in glued strips, grain along u"}, color=c, normal=normal(-pores * 0.6 + fiber * 0.05 - glue * 0.5, 0.8), roughness=0.5 + 0.08 * fiber + 0.2 * pores)
# Leaf: 0.026 x 0.052 m, tip at the top, fine side veins
H, W = 1024, 512; y, x = np.mgrid[0:H, 0:W]; u = x / W - 0.5; v = 1 - y / H; vein = np.abs(((v * 11 - np.abs(u) * 5.2) % 1) - 0.5) * 2; side = np.clip((vein - 0.90) / 0.10, 0, 1) * np.clip(np.abs(u) * 14, 0, 1); mid = np.exp(-(u / (0.012 * (1.25 - v))) ** 2); q = noise((H, W), 60, 60, 8); f = noise((H, W), 5, 5, 9)
c = np.array([0.165, 0.295, 0.115]) * (1 + 0.10 * q + 0.03 * f)[..., None]; c = c * (1 - 0.35 * side[..., None]) + np.array([0.27, 0.41, 0.17]) * 0.35 * side[..., None]; c = c * (1 - 0.6 * mid[..., None]) + np.array([0.42, 0.54, 0.24]) * 0.6 * mid[..., None]
save("leaf-gloss-dark", {"color": "#ffffff", "roughness": 0.42, "roughness_range": [0.34, 0.55], "size_m": [0.026, 0.052], "normal_strength": 0.8, "translucency": 0.12, "texels_per_m": 19000, "about": "Picture of one leaf, uv 0 to 1, tip at the top"}, color=c, normal=normal(-3.0 * mid - 0.8 * side + 0.3 * f, 0.5), roughness=0.5 + 0.12 * q)
save("glass-vase-green", {"color": "#5b8c62", "roughness": 0.07, "translucency": 0.4, "about": "Green pressed glass that lets some light through"})
save("enamel-mixer-white", {"color": "#f0efec", "roughness": 0.17, "roughness_range": [0.12, 0.24], "normal_strength": 0.2, "size_m": [0.25, 0.25], "texels_per_m": 2048, "about": "Glossy white powder coat with a faint orange peel"}, normal=normal(noise((512, 512), 5, 5, 11), 0.10), roughness=0.5 + 0.12 * noise((512, 512), 60, 60, 12))
save("glass-lamp-frosted", {"color": "#f1efea", "roughness": 0.42, "roughness_range": [0.36, 0.5], "translucency": 0.55, "size_m": [0.2, 0.2], "texels_per_m": 2560, "about": "White frosted lamp glass"}, roughness=0.5 + 0.1 * noise((512, 512), 8, 8, 13))
