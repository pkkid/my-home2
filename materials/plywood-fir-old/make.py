"""The plywood sheet in the basement: a piece of materials/plywood-fir, turned upright and darkened to orange brown by fifty years.
Run: uv run -q --with numpy --with scipy --with opencv-python-headless materials/plywood-fir-old/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
K = 720; W, H = 576, 778; src = ROOT / "materials/plywood-fir"; box = lambda f: cv2.resize(np.rot90(cv2.imread(str(src / f))[200:200 + 671, 600:600 + 906]), (W, H), interpolation=cv2.INTER_AREA)
c = lin(box("color.jpg")[..., ::-1].astype(np.float32) / 255); y = c @ np.array([.3, .59, .11], np.float32); m = y.mean(); t = np.clip(y / m, .2, 1.5)[..., None] ** 1.35; old = srgb(lin(rgb("#b0703c")) * t * np.exp(.10 * cloud((H, W), K, 5, .5, .05, 1.4))[..., None]).astype(np.float32)
save("plywood-fir-old", np.clip(old, 0, 1), relief(-.00006 * (1 - np.clip(y / m, 0, 1.2)), K, .6), .62 - .05 * np.clip(y / m - 1, -1, 1), (W / K, H / K), "Old plywood that has turned orange brown, grain along v", source="drawn by materials/lumber-treated-tan/make.py", texels=K)
