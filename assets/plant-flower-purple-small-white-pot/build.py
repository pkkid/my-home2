"""Small artificial plant with pointed leaves and a few purple flowers, in a round white pot."""
from bl.common import *
from bathkit import *

from grass import *


def build():
    rounded(0.0330, 0.0250, 0.0640); sprigs(33, 24, 0.086, 8, 0.0240, 0.0068, "leaf-faux-dark", 0.052, droop=0.5, spread=0.62); rnd = random.Random(7)
    flowers(33, [(0.030 * math.cos(a + rnd.uniform(-0.3, 0.3)) * k, 0.030 * math.sin(a) * k, z + rnd.uniform(-0.006, 0.006), 0.9 * k) for a, k, z in ((0.4, 1.15, 0.112), (1.9, 1.2, 0.104), (3.3, 1.2, 0.114), (4.8, 1.2, 0.106), (2.6, 0.35, 0.150), (5.6, 0.6, 0.134))], "leaf-faux-purple", size=0.0175)
