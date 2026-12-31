"""Clean machine enamel with the faintest orange peel: `paint-tractor-green` (bright green body), `paint-tractor-yellow` (wheel rims, side stripe), `paint-burner-green` (pump of the boiler),
`paint-rim-silver` (small bright parts), and `paint-deck-gray` (cutting deck and frame).   uv run -q --with numpy --with scipy --with opencv-python-headless materials/paint-tractor-green/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
n, k = 512, 1600
for name, c, rough, seed, note in (("paint-tractor-green", "#226b27", .24, 1, "Bright green machine enamel"), ("paint-burner-green", "#1e4233", .24, 1, "Deep green machine enamel"), ("paint-tractor-yellow", "#d6af04", .28, 4, "Warm yellow machine enamel"), ("paint-rim-silver", "#b4b5b2", .36, 2, "Light gray wheel enamel"), ("paint-deck-gray", "#3a3d3f", .42, 3, "Dark gray powder coat")):
    a, b = cloud((n, n), k, seed, .2, .03), cloud((n, n), k, seed + 9, .006, .0015, .4); C = lin(np.broadcast_to(rgb(c), (n, n, 3))) * np.exp(.012 * a)[..., None]
    save(name, srgb(C), relief(.0000045 * b, k, .8), np.clip(rough + .018 * a + .008 * b, 0, 1), (n / k, n / k), note, "drawn by materials/paint-tractor-green/make.py", "Original work", k)
