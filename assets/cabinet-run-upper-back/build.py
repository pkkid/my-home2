"""The wall cabinets at the back: two tall groups and a short pair over the sink. x and y are house coordinates minus the layout position.
The three doors on the right open. Plates and bowls stand behind the first one, drinking glasses behind the pair (owner)."""
from cabinetry import *
CX, CY, CZ = 3.73, 6.046, 1.36; X = lambda x: x - CX; Z = lambda z: z - CZ; FACE = 5.912 - CY; FRAME = FACE + T; WALL = 6.18 - CY
OPEN = {4.089: "door-plates", 4.614: "door-glasses-left", 5.114: "door-glasses-right"}


def build():
    P, H = [], []; n = 0; up = Z(2.081)
    for a, b, z in ((1.843, 3.208, 1.36), (3.2075, 4.0575, 1.634)): P.append(board((X(a), FRAME, Z(z)), (X(b), WALL, up), bevel=0.0012 if z < 1.5 else 0, seed=n)); n += 1
    zs = [(Z(1.390), Z(2.034))]; P += carcass(X(4.057), X(5.598), Z(1.36), up, FRAME, WALL, [(X(4.105), X(4.556), zs), (X(4.630), X(5.086), zs), (X(5.123), X(5.555), zs)], seed=20,
        shelves=[(X(4.076), X(4.5835), Z(1.632), 0.205), (X(4.076), X(4.5835), Z(1.842), 0.205), (X(4.6025), X(5.579), Z(1.604), 0.205), (X(4.6025), X(5.579), Z(1.820), 0.205)], walls=[(X(4.593), Z(1.379), Z(2.062))])
    for a, b, h in ((1.864, 2.27, "left"), (2.305, 2.71, "right"), (2.75, 3.175, "left"), (3.233, 3.609, "left"), (3.638, 4.018, "right"), (4.089, 4.572, "right"), (4.614, 5.095, "left"), (5.114, 5.571, "right")):
        n += 1; z0 = Z(1.646 if 3.2 < a < 4 else 1.374); z1 = Z(2.05); s = -1 if h == "left" else 1; opens = OPEN.get(a)
        knob = pull(X(b - 0.028 if s < 0 else a + 0.028), z0 + 0.118, FACE, True); H.extend(hinges(X(a if s < 0 else b), z0, z1, FRAME, s, 0.065))
        if opens: hinged(opens, [leaf(X(a), X(b), z0, z1, FACE, n), knob], (X(a - 0.0036 if s < 0 else b + 0.0036), FRAME - 0.004, (z0 + z1) / 2))
        else: P.append(door(X(a), X(b), z0, z1, FACE, n)); H.append(knob)
    P.append(crown(X(1.843), X(5.598) , FACE - 0.012, Z(2.074), Z(2.12), WALL, (False, False)))
    finish("cabinets", P); finish("hardware", H)
