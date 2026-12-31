"""Soft square pillow in black velvet with no piping, a little slumped, leaning back as against a sofa."""
from bl.common import *
import cushionkit as soft


def build(): soft.pillow("pillow", 0.520, "velvet-black", 3600, stuffing=4.8, seed=34, slack=.050, corner=.030)
