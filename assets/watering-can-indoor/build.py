"""A small watering can for houseplants: round enameled body, long thin spout toward -X, and a wire handle with a roll of oak on top. The hand goes around the roll, the origin of assets/hand-rung."""
from garagekit import *

M, W = "enamel-blue-gray", "wood-oak"
CX, R, H, TOP = 0.110, 0.064, 0.125, 0.222      # middle and radius of the body, its height, and the middle of the roll


def bow(P, R, n=5):
    """A smooth curve through all points, with their radii."""
    Q = [P[0] * 2 - P[1], *P, P[-1] * 2 - P[-2]]; S = [R[0], *R, R[-1]]; out, wide = [], []
    for i in range(1, len(Q) - 2):
        for k in range(n):
            t = k / n; f = lambda a, b, c, d: 0.5 * (b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3); out.append(f(*Q[i - 1:i + 3])); wide.append(f(*S[i - 1:i + 3]))
    return out + [P[-1]], wide + [R[-1]]


def build():
    at = V((CX, 0, 0)); p = []
    p.append(turned([(0, 0.0030), (R - 0.008, 0.0030), (R - 0.006, 0.0), (R - 0.002, 0.0006), (R, 0.0040), (R - 0.0005, 0.050), (R - 0.0030, 0.090), (R - 0.0085, H - 0.004), (R - 0.0080, H - 0.0010), (R - 0.0092, H + 0.0008), (R - 0.0108, H), (R - 0.0112, H - 0.005), (R - 0.0052, 0.088), (R - 0.0025, 0.050), (R - 0.0025, 0.0075), (0, 0.0065)], at, (0, 0, 1), M, 56))
    # the spout leaves the body near the bottom, rises in a soft bow, and ends in a small lip that is cut level
    way = [V(q) for q in ((CX - R + 0.010, 0, 0.026), (CX - R - 0.012, 0, 0.032), (CX - R - 0.042, 0, 0.052), (CX - R - 0.085, 0, 0.098), (CX - R - 0.125, 0, 0.146), (CX - R - 0.160, 0, 0.183), (CX - R - 0.192, 0, 0.203), (CX - R - 0.214, 0, 0.206), (CX - R - 0.224, 0, 0.202))]
    way, wide = bow(way, [0.0150, 0.0135, 0.0108, 0.0084, 0.0070, 0.0062, 0.0058, 0.0058, 0.0062]); p.append(pipe(way, wide, M, segments=20, caps=False)); d = (way[-1] - way[-2]).normalized()
    p.append(turned([(0.0062, 0), (0.0068, 0.0006), (0.0066, 0.0014), (0.0050, 0.0014), (0.0046, 0.0004), (0.0044, -0.012), (0, -0.012)], way[-1], d, M, 20, 50)); p.append(turned([(0.0150, 0), (0.0172, 0.0012), (0.0168, 0.0034), (0.0134, 0.0050)], (CX - R + 0.004, 0, 0.0275), (-1, 0, 0.18), M, 24, 60))
    # the handle: one wire from the front of the rim over the top to the back, flattened where it meets the body
    r = R - 0.0070; p.append(pipe([(CX - r, 0, H - 0.012), (CX - r - 0.004, 0, TOP - 0.02), (CX - 0.050, 0, TOP), (CX + 0.050, 0, TOP), (CX + r + 0.004, 0, TOP - 0.02), (CX + r, 0, H - 0.012)], 0.0027, "steel-galvanized", bend=0.024, segments=10))
    for s in (-1, 1): p.append(turned([(0.0075, 0), (0.0072, 0.0016), (0.0040, 0.0030), (0, 0.0032)], (CX + s * (r - 0.0002), 0, H - 0.012), (s, 0, 0), "steel-galvanized", 16))
    p.append(turned([(0.0030, 0), (0.0092, 0.0004), (0.0104, 0.0020), (0.0124, 0.020), (0.0130, 0.041), (0.0124, 0.062), (0.0104, 0.080), (0.0092, 0.0816), (0.0030, 0.082)], (CX - 0.041, 0, TOP), (1, 0, 0), W, 24, 50)); grain(p[-1], "x")
    fuse("can", p, "dynamic")
    water = turned([(R - 0.0085, 0), (0, 0.0001)], (CX, 0, 0.101), (0, 0, 1), "glass-clear", 40, role="glass"); water.name = "water"
