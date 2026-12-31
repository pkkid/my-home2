"""A wide steel frying pan with sloped sides, and what can be cooked in it. The handle points toward -Y."""
from tableware import *
from dinner import in_pan
from leftovers import crumbs, smear


def build():
    fuse("pan", [turned([(0, 0), (0.100, 0), (0.104, 0.001), (0.113, 0.010), (0.1255, 0.040), (0.1300, 0.0460)], (0, 0, 0), (0, 0, 1), "steel-brushed", 64, 60, role="dynamic"), turned([(0.1300, 0.0460), (0.1296, 0.0472), (0.1270, 0.0462), (0.1232, 0.0400), (0.1110, 0.0115), (0.1020, 0.0040), (0, 0.0036)], (0, 0, 0), (0, 0, 1), "metal-aluminum-satin", 64, 60, role="dynamic"), *grip(0.122, 0.037, 0.175)], "dynamic")
    fuse("leftovers", [smear(0.012, 0.010, 0.0038, 0.030, "food-egg-cooked", 6, 0.0006), *crumbs(12, 0.075, 0.0036, "food-egg-cooked", 7)], "dynamic"); in_pan(0.0037)
