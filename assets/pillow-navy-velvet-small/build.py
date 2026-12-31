"""Small navy velvet throw pillow, piped edge, soft corners, leaning back as against a sofa."""
from bl.common import *
import cushionkit as soft


def build():
    soft.pillow("pillow", 0.470, "velvet-navy", 3900, stuffing=12, slack=0.065, bend=0.10, seed=8, piping=0.004, corner=0.028)
