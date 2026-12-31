"""The same shelf for a corner: one board along the right wall (47 cm), a second one from the corner along the front wall. Origin: under the middle of the long board, whose wall is at +Y; the corner is at +x."""
from kidkit import *


from wallkit import shelf_board, bracket


def build():
    shelf_board("board", -0.235, 0.233, -0.065, 0.065, "wood-walnut-warm", 4); b = shelf_board("board-2", 0.0600, 0.303, -0.065, 0.065, "wood-walnut-warm", 9); b.data.transform(Matrix.Translation((0.168, 0, -0.0005)) @ Matrix.Rotation(math.radians(-90), 4, "Z")); parts = bracket(-0.160, 0.065, 0.105) + bracket(0.080, 0.065, 0.105); side = bracket(0.235, 0.065, 0.105)
    for o in side: o.data.transform(Matrix.Translation((0.168, 0, 0)) @ Matrix.Rotation(math.radians(-90), 4, "Z") @ o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    fuse("brackets", parts + side)
