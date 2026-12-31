"""Wind chime left of the window."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


M, G = "metal-aluminum-satin", "metal-lead-dark"


def fly(z, s, turn, tilt=.25):
    pts = [(0, -.10), (.10, -.42), (.36, -.62), (.62, -.50), (.60, -.22), (.42, -.02), (.80, .20), (1, .52), (.82, .74), (.44, .62), (.12, .22), (0, .12)]; out = []
    for k in (-1, 1):
        o = extrude("wing", [(k * x * s, y * s) for x, y in (pts if k > 0 else pts)], .0012, G, bevel=0); o.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(k * tilt, 4, "Z")); out.append(o)
    return out


def build():
    P = [rod("thread", [(0, 0, .02), (0, 0, .78)], .0006, M, 5)]; P += fly(.055, .062, .15) + fly(.655, .050, .5) + fly(.705, .046, -.6) + fly(.575, .040, 1.2)
    for i in range(4): a = i * 1.571 + .4; r = .030; z1 = .56 - .012 * i; h = .20 + .045 * i; P.append(lathe("tube", [(.0050, 0), (.0062, 0), (.0062, h), (.0050, h), (.0050, 0)], M, segments=14)); P[-1].location = (r * math.cos(a), r * math.sin(a), z1 - h); apply_transform(P[-1]); P.append(rod("line", [(r * math.cos(a), r * math.sin(a), z1 - .01), (0, 0, .61)], .0005, M, 4))
    for z in (.13, .145, .16): b = lathe("bead", [(0, -.006), (.005, -.003), (.005, .003), (0, .006)], "glass-edge-clear", segments=10); b.location = (0, 0, z); P.append(apply_transform(b))
    fuse("chime", P); middle()
