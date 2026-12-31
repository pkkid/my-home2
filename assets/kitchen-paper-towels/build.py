"""Paper towels on a black stand."""
from bl.common import *
from appliance import turn, together


def build(): together("towels", [turn("base", [(0, 0), (0.080, 0), (0.082, 0.004), (0.080, 0.010), (0.020, 0.014), (0, 0.014)], "metal-black-powder"), turn("pole", [(0.006, 0.013), (0.006, 0.305), (0.012, 0.308), (0.015, 0.318), (0.010, 0.330), (0, 0.334)], "metal-black-powder", segments=20), turn("roll", [(0.021, 0.0145), (0.058, 0.0145), (0.0610, 0.017), (0.0615, 0.150), (0.0610, 0.290), (0.058, 0.2935), (0.021, 0.2935), (0.021, 0.0145)], "paper-white-roll", segments=48)])
