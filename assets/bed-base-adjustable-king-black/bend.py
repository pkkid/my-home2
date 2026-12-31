"""How the adjustable bed bends. The web app applies the same rule to every point of the deck, the mattress, and everything that lies on it.

Bed coordinates: x across, y along the bed with the head at +y, z up from the floor, the middle of the bed at 0, 0.
A point turns around a hinge line at the height of the deck. How much of the full angle it gets depends only on y: nothing below the
blend zone, everything above it, a smooth step in between. The zone is 0.25 m wide at the deck and grows with the height above it.
Without that growth the top of the mattress would have to be shorter than nothing on the inside of the curve and would fold into itself."""
import numpy as np

LENGTH, DECK = 2.03, 0.33                                   # length of the deck; height of its top, where the hinges are
BACK, KNEE = (0.55 - 0.5) * LENGTH, (0.33 - 0.5) * LENGTH    # hinge lines, y
BLEND, WIDEN = 0.25, 1.35


def step(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def bend_points(P, back=0.0, leg=0.0, widen=WIDEN):
    """P: n x 3 in bed coordinates. back, leg: degrees, 0 to 55 and 0 to 25."""
    P = np.asarray(P, float); y, h = P[:, 1], P[:, 2] - DECK; out = P.copy()
    for hinge, angle, side, grow in ((BACK, back, 1, widen), (KNEE, leg, -1, widen * .5)):
        w = BLEND + grow * np.maximum(h, 0); a = np.radians(angle) * step(.5 + side * (y - hinge) / w); dy = y - hinge
        out[:, 1] += dy * np.cos(a) - side * h * np.sin(a) - dy; out[:, 2] += side * dy * np.sin(a) + h * np.cos(a) - h
    return out
