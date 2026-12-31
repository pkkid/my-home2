"""Four materials of the study: gray velvet of the sofa, the coppery wood of the blinds, and the pale gray-brown wood of the electric fireplace, and the honey oak of the bookcase.
Run: uv run -q --with pillow --with numpy materials/study-velvet-gray/make.py"""
import json, pathlib, shutil
import numpy as np
from PIL import Image
R = pathlib.Path(__file__).resolve().parents[1]
for name, src, dye, keep, about, more in (
    ("study-velvet-gray", "velvet-navy", (106, 103, 99), 0.55, "Gray velvet of the study's sofa", {"sheen": 0.22, "sheen_color": "#b4afa8", "sheen_roughness": 0.35}),
    ("study-wood-copper", "wood-cherry-honey", (158, 98, 68), 0.45, "Coppery wood of the study's blinds, satin", {}),
    ("study-wood-honey", "wood-oak-honey", (186, 130, 74), 0.40, "Honey oak of the study's bookcase", {}),
    ("study-wood-greige", "wood-cherry-honey", (186, 178, 164), 0.35, "Pale gray-brown wood, washed", {"roughness_range": [0.45, 0.6]})):
    f = R / name; f.mkdir(exist_ok=True); spec = json.loads((R / src / "material.json").read_text()); a = np.asarray(Image.open(R / src / "color.jpg").convert("RGB").resize((1024, 1024)), float); l = a.mean(2, keepdims=True); l /= l.mean()
    Image.fromarray(np.clip(np.array(dye)[None, None] * (1 - keep + keep * l), 0, 255).astype(np.uint8)).save(f / "color.jpg", quality=90)
    for k in ("normal", "roughness"): shutil.copyfile(R / src / f"{k}.jpg", f / f"{k}.jpg")
    old = spec.get("source"); spec = {k: v for k, v in spec.items() if k not in ("dyed", "about", "source", "id")}
    (f / "material.json").write_text(json.dumps({"id": name, "about": about, "source": f"{old if isinstance(old, str) else old[-1]}, recolored by materials/study-velvet-gray/make.py", **spec, **more}, indent=2) + "\n")
