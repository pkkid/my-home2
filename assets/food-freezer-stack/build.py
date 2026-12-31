"""Two pizza boxes that lie on each other, with a box of waffles and a box of peas on top."""
from groceries import *


def carton(at, size, top, side, yaw=0.0):
    """A closed box that lies flat, printed on its top and all around. at: under its middle."""
    a, b, h = size[0] / 2, size[1] / 2, size[2]; Q = [picture(top, [(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h)], FROZEN), quad("under", [(-a, b, 0), (a, b, 0), (a, -b, 0), (-a, -b, 0)], "cardboard-gray")]
    for p, q in (((-a, -b), (a, -b)), ((a, -b), (a, b)), ((a, b), (-a, b)), ((-a, b), (-a, -b))): Q.append(picture(side, [(*p, 0), (*q, 0), (*q, h), (*p, h)], FROZEN))
    return [place(q, at, (0, 0, yaw)) for q in Q]


def build():
    P = carton((0, 0, 0.0005), (0.255, 0.255, 0.034), "pizza", "pizza-side", 1.5) + carton((0.004, 0.003, 0.0350), (0.255, 0.255, 0.034), "pizza", "pizza-side", -2)
    P += carton((-0.012, -0.030, 0.0695), (0.200, 0.130, 0.059), "waffles", "waffles-top", 4); together("boxes", P)
