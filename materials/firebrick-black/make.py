"""Black-painted firebrick panels inside a gas insert: 0.2 x 0.065 bricks with shallow joints, sooty and matte.
Run: uv run --with numpy --with scipy --with opencv-python-headless materials/firebrick-black/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

k = 1280; H, W = 768, 1024; SIZE = (W / k, H / k)
col, row, u, v, px, py = grid((H, W), 4, 8, 0.5); e = 0.0045 * k; d = rounded(u - e, v - e, px - 2 * e, py - 2 * e, 4); body = step(-1, 5, d); tone = each(32, 5)[row * 4 + col]
rough = cloud((H, W), k, 3, 0.03, 0.001, 0.6); soot = cloud((H, W), k, 4, 0.5, 0.06, 1.4)
c = ramp(0.5 * tone + 0.35 * rough + 0.7 * soot, [(-2, "#161413"), (0, "#24211f"), (2, "#38332f")], True); c = mix(rgb("#141211"), c, 0.35 + 0.65 * body)
save("firebrick-black", c, relief(0.0022 * body + 0.00025 * rough, k, 0.8), 0.86 + 0.04 * soot, SIZE, "Sooty black firebrick lining", texels=1280)
