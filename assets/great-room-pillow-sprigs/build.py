"""Ivory lumbar pillow with printed sprigs"""
from bl.common import *
from pillow import pillow


def build(): pillow("pillow", .54, .33, "fabric-print-sprigs", 3000, 24, .15, seed=5, slump=.25, wall=None)
