"""Cream linen throw pillow with a floral print, piped in the same cloth, leaning back as against a sofa."""
from bl.common import *
import cushionkit as soft


def build():
    soft.pillow("pillow", 0.522, "fabric-floral-cream", 3950, stuffing=6.5, seed=12, piping=0.004, print_size=0.54)
