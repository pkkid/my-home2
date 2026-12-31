"""Young jade plant in a low pale green bowl on a foot."""
from bl.common import *
from potted import *


def build():
    turned("pot", [(0, 0), (0.036, 0), (0.038, 0.0015), (0.0385, 0.012), (0.041, 0.016), (0.058, 0.0195), (0.0615, 0.0225), (0.063, 0.027), (0.0635, 0.052), (0.0628, 0.0545), (0.0605, 0.055), (0.0588, 0.0535), (0.058, 0.030)], "ceramic-matte-sage", segments=52, angle=40, role="dynamic"); soil(0.046, 0.0586, 7, dome=0.004); B, S = Green(), Green(); jade(B, S, 0.048, 0.050, 5, stems=6)
    B.done("leaves", "leaf-jade"); S.done("stems", "bark-oak")
