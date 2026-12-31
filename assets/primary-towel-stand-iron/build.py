"""Towel stand in the back right corner."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


M = "iron-black-satin"


def build():
    P = []; X = .34
    for s in (-1, 1):
        x = s * X; P.append(rod("leg", shapes.bend([(x, -.145, 0), (x, -.115, .16), (x, -.075, .45), (x, -.080, .66), (x, -.055, .80), (x, 0, .850), (x, .055, .80), (x, .080, .66), (x, .075, .45), (x, .115, .16), (x, .145, 0)], 5), .0058, M, 8))
        sp = [(x, .030 * (1 - k / 26) * math.cos(k * .42) * 1.4, .655 + .042 * (1 - k / 26) * math.sin(k * .42) * 1.4) for k in range(24)]; P.append(rod("scroll", sp, .0040, M, 7)); P.append(rod("brace", [(x, -.092, .30), (x, .092, .30)], .0045, M, 7)); P.append(rod("brace", [(x, -.077, .56), (x, 0, .595), (x, .077, .56)], .0045, M, 7))
        for y in (-.145, .145): P.append(place_(lathe("foot", [(0, 0), (.010, 0), (.011, .004), (.007, .010), (0, .011)], M, segments=14), (x, y, 0)))
    for y, z in ((-.078, .700), (0, .850), (.078, .700)): P.append(rod("bar", [(-X, y, z), (X, y, z)], .0055, M, 8))
    P.append(rod("low", [(-X, 0, .30), (X, 0, .30)], .0050, M, 8)); fuse("stand", P)
    a = bath.towel("teal", .38, .47, .38, (-.12, -.078, .700), "towel-terry-teal", seed=3); b = bath.towel("white", .34, .30, .28, (.02, .0, .850), "towel-terry-white", seed=8); fuse("towels", a + b)


def place_(o, at): o.location = at; return apply_transform(o)
