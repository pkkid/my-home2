"""Small glossy white ball."""
from famkit import *


def build():
    o = lathe("ball", [(0, 0), (0.0068, 0), (0.0080, 0.0006)] + [(0.020 * math.sin(a), 0.0197 - 0.0203 * math.cos(a)) for a in (math.radians(d) for d in range(32, 180, 11))] + [(0, 0.040)], "ceramic-white", segments=28, role="dynamic"); smooth(o, 60)
