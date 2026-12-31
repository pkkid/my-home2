"""Household bulb for the bathroom lights."""
from bathkit import *


def bulb(name, at, toward=(0, 0, 1), size=1.0, segments=20):
    """at: where the glass meets the metal. size 1 is 60 mm across."""
    k = size / 1000; g = turned(name, [(12.6 * k, -2 * k), (13.0 * k, 2 * k), (15.4 * k, 11 * k), (20.0 * k, 23 * k), (25.6 * k, 36 * k), (29.0 * k, 47 * k), (30.0 * k, 56 * k), (28.8 * k, 65 * k), (24.6 * k, 74 * k), (17.0 * k, 81.5 * k), (8.4 * k, 85.6 * k), (0, 86.6 * k)], "bulb-warm", segments=segments, role="light", angle=80, at=at, toward=toward)
    s = turned(name + "-base", [(0, -13 * k), (11.8 * k, -12 * k), (13.2 * k, -10 * k), (13.2 * k, 0.5 * k), (12.8 * k, 1.2 * k)], "metal-aluminum-satin", segments=segments, at=at, toward=toward); return g, s
