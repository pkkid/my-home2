"""The wall cabinets at the front: three pairs of short doors, the stile beside the cubby, and the panel that hides the side of the microwave."""
from cabinetry import *
CX, CY, CZ = 3.15, 3.576, 1.706; X = lambda x: CX - x; Z = lambda z: z - CZ; FACE = -0.154; FRAME = FACE + T; WALL = CY - 3.42


def build():
    P, H = [], []; up = Z(2.081); P.append(board((X(4.311), FRAME, 0), (X(1.843), WALL, up), bevel=0.001, seed=1))
    P.append(board((X(4.345), FRAME - 0.004, Z(1.372)), (X(4.3105), WALL, up), bevel=0.0015, seed=2)); P.append(board((X(3.505), FRAME, Z(1.365)), (X(3.4305), WALL, 0.0005), bevel=0.0012, seed=3))
    for k, (a, b, side) in enumerate(((4.300, 3.915, "left"), (3.888, 3.512, "right"), (3.486, 3.182, "left"), (3.160, 2.826, "right"), (2.785, 2.390, "left"), (2.366, 1.965, "right"))):
        p, q = X(a), X(b); z0, z1 = Z(1.722), Z(2.05); s = -1 if side == "left" else 1; P.append(door(p, q, z0, z1, FACE, 10 + k)); H.append(pull(q - 0.028 if s < 0 else p + 0.028, z0 + 0.095, FACE, True)); H.extend(hinges(p if s < 0 else q, z0, z1, FRAME, s, 0.055))
    P.append(crown(X(4.345), X(1.843), FACE - 0.012, Z(2.074), Z(2.12), WALL, (False, False))); finish("cabinets", P); finish("hardware", H)
