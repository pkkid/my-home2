"""A white bowl of green grapes and a lemon, and beside it a block of cheddar on a box of butter."""
from groceries import *


def build():
    x = -0.075; P = [tube_bottle("bowl", [(0.0, 0.0030), (0.032, 0.0030), (0.036, 0.0), (0.041, 0.0010), (0.043, 0.0060), (0.062, 0.0200), (0.077, 0.0380), (0.0855, 0.0580), (0.0868, 0.0595), (0.0855, 0.0605), (0.0835, 0.0590), (0.0740, 0.0390), (0.058, 0.0230), (0.036, 0.0110), (0.0, 0.0090)], "ceramic-white", (x, 0.0), 56)]
    P += [place(o, (x + 0.002, 0.026, 0.031), (0, 0, 14), 0.80) for o in grapes(3, 34)] + [place(o, (x - 0.004, 0.004, 0.0185), (0, 0, 190), 0.74) for o in grapes(8, 22)]; P += lying(lemon(2), (x + 0.004, -0.034, 0.031), 12)
    b, w, d, h = 0.0930, 0.066, 0.035, 0.050; P.append(solid("butter-box", b - w, b + w, 0.0002, h, -d, d, "paint-trim-white", r=0.0012, e=0.0008)); k = 0.0004; P += [picture("butter", [(b - w, -d - k, 0), (b + w, -d - k, 0), (b + w, -d - k, h), (b - w, -d - k, h)]), picture("butter", [(b + w, d + k, 0), (b - w, d + k, 0), (b - w, d + k, h), (b + w, d + k, h)])]
    w, d, z, h = 0.056, 0.024, 0.0506, 0.040; P.append(solid("cheese", b - w, b + w, z, z + h, -d, d, "cheese-cheddar", r=0.004, e=0.003)); P.append(picture("cheddar", [(b - 0.043, -d - k, z + 0.003), (b + 0.027, -d - k, z + 0.003), (b + 0.027, -d - k, z + 0.037), (b - 0.043, -d - k, z + 0.037)]))
    together("food", P, "dynamic")
