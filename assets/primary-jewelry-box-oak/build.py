"""Jewelry chest on the tall chest."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


def build():
    P = [board("body", (-.105, -.062, .022), (.105, .070, .285), OAK, "z", .002, 2), board("foot", (-.118, -.078, 0), (.118, .078, .024), OAK, "x", .005, 3), board("top", (-.120, -.080, .284), (.120, .080, .310), OAK, "x", .007, 4)]
    for s in (-1, 1):
        for i in range(4): P.append(rod("reed", [(s * (.078 + .0072 * i), -.063, .030), (s * (.078 + .0072 * i), -.063, .278)], .0036, OAK, 8, role="shell"))
    for i in range(4): z = .032 + i * .062; P.append(board("drawer", (-.070, -.072, z), (.070, -.058, z + .056), OAK, "x", .003, 8 + i)); P.append(rod("pull", shapes.bend([(-.016, -.073, z + .030), (-.012, -.081, z + .026), (.012, -.081, z + .026), (.016, -.073, z + .030)], 4), .0018, "metal-brass-antique", 6))
    fuse("box", P)
