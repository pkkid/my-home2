"""Navy velvet throw pillow, piped edge, soft corners, leaning back as against a sofa."""
from bl.common import *
import cushionkit as soft


def build():
    soft.pillow("pillow", 0.522, "velvet-navy", 3900, stuffing=10, slack=0.065, bend=0.10, seed=4, piping=0.004, corner=0.030)
