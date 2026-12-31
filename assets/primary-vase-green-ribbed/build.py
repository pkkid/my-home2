"""Vase on the tall chest."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


def build():
    prof = shapes.smooth_line([(.052, 0), (.060, .02), (.071, .08), (.074, .14), (.066, .20), (.052, .25), (.040, .285), (.038, .305), (.050, .325), (.046, .338), (.047, .352), (.052, .360)], 60); n = 52; rings = []
    for r, z in prof + [(.046, .358), (.038, .33), (.034, .30), (.040, .26)]: d = .0022 * max(0, min(1, (z - .015) / .04, (.27 - z) / .05)); rings.append([((r + d * math.cos(18 * t) + d * .35 * math.sin(z * 190)) * math.cos(t), (r + d * math.cos(18 * t) + d * .35 * math.sin(z * 190)) * math.sin(t), z) for t in (2 * math.pi * k / n for k in range(n))])
    o = bath.loft("vase", rings, "glaze-olive-green", first=True, last=True, angle=60); o["role"] = "shell"
