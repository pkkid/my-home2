"""Eight wine glasses that hang by their feet in the rack under the bar cabinet. Height 0 is the underside of the cabinet."""
from appliance import *


def build():
    G = []
    for i in range(4):
        for j in range(2): G.append(turn("glass", [(0, -0.0135), (0.0345, -0.0125), (0.0345, -0.0145), (0.012, -0.0165), (0.0042, -0.022), (0.0036, -0.050), (0.0040, -0.095), (0.010, -0.103), (0.028, -0.118), (0.0365, -0.142), (0.0345, -0.170), (0.0295, -0.196), (0.0285, -0.196), (0.0335, -0.170), (0.0352, -0.142), (0.027, -0.120), (0.008, -0.106), (0, -0.104)], GLASS, (-0.300 + i * 0.200, -0.055 + j * 0.10, 0), role="glass", segments=28))
    together("glasses", G, "glass")
