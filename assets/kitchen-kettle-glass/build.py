"""Electric glass kettle on its base, half full of water."""
from appliance import *
B = "plastic-black-satin"


def build():
    P = [turn("base", [(0, 0), (0.078, 0), (0.080, 0.004), (0.078, 0.018), (0.070, 0.022), (0, 0.022)], B), turn("foot", [(0, 0.022), (0.072, 0.022), (0.076, 0.028), (0.076, 0.046), (0.073, 0.050), (0, 0.050)], STEEL), turn("collar", [(0.060, 0.198), (0.066, 0.199), (0.066, 0.216), (0.058, 0.222), (0, 0.226)], B), turn("knob", [(0, 0), (0.012, 0), (0.014, 0.010), (0.010, 0.014), (0, 0.014)], B, (0, 0, 0.224), segments=20)]
    P.append(sweep("handle", path([(0.060, 0, 0.209), (0.105, 0, 0.212), (0.122, 0, 0.185), (0.118, 0, 0.120), (0.104, 0, 0.062), (0.070, 0, 0.038)], 6), rr(-0.013, 0.013, -0.007, 0.007, 0.006, 3), B, up=(0, 1, 0), hard=False, angle=60)); P.append(solid("spout", -0.092, -0.055, 0.196, 0.216, -0.018, 0.018, B, r=0.008, e=0.004)); together("kettle", P)
    together("glass", [turn("jug", [(0.0735, 0.050), (0.0735, 0.100), (0.0700, 0.150), (0.0620, 0.199)], GLASS, role="glass", segments=48)], "glass"); together("water", [turn("water", [(0.0715, 0.0505), (0.0715, 0.100), (0.0705, 0.112), (0, 0.112)], "liquid-water", role="glass", segments=48)], "glass")
