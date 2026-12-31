"""Five garden cushions in a pile, burgundy and cream."""
from lowerkit import *


def build():
    z = 0.0
    for i, (m, h) in enumerate((("fabric-floral-cream", 0.095), ("fabric-floral-cream", 0.095), ("basement-cloth-burgundy", 0.085), ("basement-cloth-burgundy", 0.085), ("fabric-floral-cream", 0.095))):
        w = 0.475 - 0.008 * (i % 3); d = 0.235 - 0.006 * (i % 2); s = 0.006 * (-1) ** i; o = cushion("c", rounded([(-w + s, -d), (w + s, -d), (w + s, d), (-w + s, d)], 0.045, 5), z, z + h, m, edge=0.034, crown=0.010, bulge=0.010, seed=i + 1); o.name = f"cushion-{i + 1}"; z += h - 0.004
