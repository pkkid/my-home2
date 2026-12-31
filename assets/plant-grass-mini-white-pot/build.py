"""Very small artificial plant: a tuft of pointed blades in a round white pot with a belly."""
from bl.common import *
from bathkit import *

from grass import *


def build():
    rounded(0.0215, 0.0150, 0.0400, belly=0.0060); rnd = random.Random(4); G = Greens(4)
    for i in range(34): q = (i + 0.5) / 34; a = i * math.radians(137.508); e = Vector((math.cos(a), math.sin(a), 0)); tilt = 0.10 + 0.62 * q; way = e * math.sin(tilt) + Vector((0, 0, math.cos(tilt))); G.blade(e * 0.011 * q ** 0.5 + Vector((0, 0, 0.029)), way, -e * math.cos(tilt) + Vector((0, 0, math.sin(tilt))), 0.066 * rnd.uniform(0.7, 1.08) * (1 - 0.30 * q), 0.0072, rnd.randrange(4), droop=-0.35, ny=4, fold=0.4, shape=lambda t: 0 if t >= 1 else min(1.0, 0.7 + t) * (1 - t ** 2.2))
    G.done("leaves", "leaf-faux-dark", both=True)
