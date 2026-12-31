"""Cherry drawer fronts under a dark rubbed stain: the figure of wood-cherry-rubbed, darker and less red, worn a touch lighter in soft clouds.
    uv run -q --with numpy --with pillow materials/wood-cherry-umber/make.py"""
import json, pathlib, shutil
import numpy as np
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; FROM = HERE.parent / "wood-cherry-rubbed"
c = (np.asarray(Image.open(FROM / "color.jpg").convert("RGB"), float) / 255) ** 2.2; want = np.array([int("452a21"[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2
rel = c / c.mean((0, 1)); rng = np.random.default_rng(3); N = c.shape[0]; f = np.fft.fftfreq(N) * N; r = np.hypot(*np.meshgrid(f * 1.8, f)); cloud = np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(r / 5) ** 2) * (r > .5)).real; cloud /= cloud.std()
out = np.clip(1 + (rel - 1) * .55, .2, 3) * (1 + .06 * cloud)[..., None] * want
Image.fromarray((np.clip(out, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)).save(HERE / "color.jpg", quality=92)
for k in ("normal.jpg", "roughness.jpg"): shutil.copy(FROM / k, HERE / k)
(HERE / "material.json").write_text(json.dumps({"id": "wood-cherry-umber", "source": "made for this project (materials/wood-cherry-umber/make.py)", "license": "Original work", "color": "#ffffff", "roughness": .36, "roughness_range": [.24, .50], "normal_strength": .35, "size_m": [.8, .8], "about": "Dark cherry drawer fronts, grain along u", "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
