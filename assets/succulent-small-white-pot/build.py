"""Small green succulent with pointed fat leaves in a square, tapered white pot."""
from bl.common import *
from bathkit import *

from greens import *


def build():
    pot_square(0.068, 0.048, 0.058); soil(rrect(0.0615, 0.0615, 0.004, 4), 0.0455); rnd = random.Random(5); G = Greens(4); gold = math.radians(137.508); n = 26
    for i in range(n):
        q = i / (n - 1); a = i * gold; e = Vector((math.cos(a), math.sin(a), 0)); rise = 1.42 - 0.98 * q ** 0.9 + rnd.uniform(-0.07, 0.07); way = e * math.cos(rise) + Vector((0, 0, math.sin(rise))); up = -e * math.sin(rise) + Vector((0, 0, math.cos(rise)))
        G.fat(e * (0.001 + 0.004 * q) + Vector((0, 0, 0.0525 - 0.004 * q)), way, up, 0.026 + 0.020 * math.sin(min(1, q * 1.3) * math.pi * 0.62) * rnd.uniform(0.9, 1.1), 0.0085 + 0.0035 * q, 0.0036 + 0.0014 * q, rnd.randrange(4), bend=0.30 + 0.25 * q, shape=lambda t: (0.75 + 0.7 * t if t < 0.36 else 1.0) * max(0.0, 1 - max(0, (t - 0.36) / 0.64) ** 1.55))
    G.done("leaves", "leaf-succulent")
