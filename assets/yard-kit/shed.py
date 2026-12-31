"""Measures of the garden shed, shared by its parts. They follow house/layout/shed.json and pipeline/shed.py, except that the windows sit 4 cm
lower and the doors end 12 cm lower: scaled from the front at O 1:57 with the camera tilt taken out, there is one lap of siding over the door trim.
Own axes: origin in the middle of the floor, front to -Y, x along the front toward the woods. House = (-11.475 - y, 14.81 + x, -0.34 + z)."""
from kit import *
W, D = 3.66, 3.05; GROUND, PLATE, EAVE, RIDGE = -0.21, 2.20, 2.29, 3.61; OVER, SIDE = 0.20, 0.20; FALL = (RIDGE - EAVE) / (D / 2 + OVER)
SKIN, STUD, THIN, EVERY = 0.015, 0.089, 0.038, 0.406; DOOR = (-1.46, 0.14, 1.97); CASE = 0.09
WIN = {"front": [(0.97, 0.74)], "right": [(0.0, 0.74)], "back": [], "left": [(-0.37, 0.74), (0.37, 0.74)]}; WZ = (1.06, 1.87); WC = 0.08
LONG = {"front": W, "back": W, "left": D, "right": D}; TRIM = "vinyl-trim-white"
top = lambda y: RIDGE - FALL * abs(y)                         # upper side of the roof


def at(side, u, z, out=0.0):
    """A point on an outside wall. u: to the right as seen from outside, 0 in the middle. out: away from the shed."""
    return Vector({"front": (u, -D / 2 - out, z), "back": (-u, D / 2 + out, z), "right": (W / 2 + out, u, z), "left": (-W / 2 - out, -u, z)}[side])


def holes(side, grow=0.0):
    h = [(c - w / 2 + WC - grow, c + w / 2 - WC + grow, WZ[0] + WC - grow, WZ[1] - WC + grow) for c, w in WIN[side]]
    return h + ([(DOOR[0] - grow, DOOR[1] + grow, -1.0, DOOR[2] + grow)] if side == "front" else [])


def spans(side, lo, hi, z0, z1):
    """Splits a strip of wall around its openings: (left, right, bottom, top)."""
    out = []; cuts = sorted({z0, z1, *[z for h in holes(side) for z in h[2:] if z0 < z < z1]})
    for a, b in zip(cuts, cuts[1:]):
        x = lo; m = (a + b) / 2
        for h in sorted(h for h in holes(side) if h[2] < m < h[3]):
            if min(h[0], hi) > x: out.append((x, min(h[0], hi), a, b))
            x = max(x, h[1])
        if x < hi: out.append((x, hi, a, b))
    return out


def board(name, side, u0, u1, z0, z1, o0, o1, mat=TRIM, bevel=0.002, role="shell"):
    """A trim board flat on a wall, standing out from o0 to o1."""
    a, b = at(side, u0, z0, o0), at(side, u1, z1, o1); return box(name, a, b, mat, bevel=bevel, role=role)
