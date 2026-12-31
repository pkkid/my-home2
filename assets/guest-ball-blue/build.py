"""Turquoise exercise ball with fine rings."""
from lowerkit import *


def build():
    """A little flat where it stands."""
    R = 0.26; prof = []
    for k in range(73): a = -math.pi / 2 + math.pi * k / 72; r = R - (0.0015 if k % 4 == 0 and 8 < k < 64 else 0); z = r * math.sin(a) + R - 0.025; prof.append((r * math.cos(a) if 0 < k < 72 else 0, max(0.0, z)))
    o = lathe("ball", prof, "vinyl-turquoise", 48); smooth(o, 80)
