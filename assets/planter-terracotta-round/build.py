"""Round terracotta pot with a rolled rim and a saucer, planted with a coral geranium."""
from bl.common import *
from planting import *


def build():
    m, h = "terracotta-clay", 0.280
    pot = turned("pot", [(0, 0.016), (0.103, 0.016), (0.1060, 0.019), (0.1430, h - 0.056), (0.1450, h - 0.054), (0.1530, h - 0.051), (0.1550, h - 0.048), (0.1590, h - 0.010), (0.1580, h - 0.003), (0.1540, h), (0.1500, h), (0.1465, h - 0.004), (0.1420, h - 0.055)], m, 64)
    dish = turned("saucer", [(0, 0), (0.1140, 0), (0.1170, 0.0020), (0.1290, 0.0280), (0.1285, 0.0305), (0.1260, 0.0310), (0.1240, 0.0295), (0.1130, 0.0085), (0.1100, 0.0070), (0, 0.0070)], m, 56); base = turned("under", [(0.103, 0.0165), (0.098, 0.0070)], m, 40); fuse("pot", [pot, dish, base])
    soil(ring(0.1440), h - 0.028, seed=4); geranium(0.118, 7, 46, 11, z=h - 0.024)
