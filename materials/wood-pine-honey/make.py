"""Clean honey pine from Poly Haven's coated_pine_02 (CC0), after it was dyed #b47d45 with pipeline tools. This step calms it: no scuffs, warm brown
knots instead of purple ones, and the even orange honey of the real table. Run it on the dyed picture, not on its own result:
uv run --with pillow --with numpy --with scipy materials/wood-pine-honey/make.py <dyed.jpg>"""
import json, pathlib, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = pathlib.Path(__file__).parent; a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float) / 255; L = a @ [0.30, 0.59, 0.11]; flat = lambda s: gaussian_filter(L, s, mode="wrap"); base = flat((6, 260))
d = L - base; d = np.where(d < 0, -0.19 * np.tanh(-d / 0.19 * 0.92), 0.05 * np.tanh(d / 0.05 * 0.7)); m = base.mean(); L2 = m + (base - m) * 0.62 + d; t = np.clip((L2 - 0.20) / 0.45, 0, 1)[..., None]
dark, mid, light = (np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255 for h in ("5a3217", "b67a3c", "d7a263")); c = np.where(t < 0.62, dark + (mid - dark) * t / 0.62, mid + (light - mid) * (t - 0.62) / 0.38)
Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype("uint8")).save(HERE / "color.jpg", quality=92, subsampling=0); r = np.asarray(Image.open(HERE / "roughness.jpg").convert("L")).astype(float) / 255; print("light", L2.mean(), L2.min(), L2.max(), "rough", r.mean())
j = json.loads((HERE / "material.json").read_text()); j["dyed"] = "honey, see make.py"; j["normal_strength"] = 0.45; (HERE / "material.json").write_text(json.dumps(j, indent=2) + "\n")
