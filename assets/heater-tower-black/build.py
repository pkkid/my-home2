"""Black tower heater with a round control on top."""
from cellarkit import *


def build():
    B = "plastic-black-matte"; a = lathe("foot", [(0.100, 0), (0.100, 0.010), (0.096, 0.016), (0.055, 0.022), (0, 0.024)], B, 40); q = sheet_of("body", [rounded(w, d, 0.045, z) for w, d, z in ((0.128, 0.118, 0.020), (0.140, 0.130, 0.030), (0.150, 0.136, 0.40), (0.146, 0.132, 0.73), (0.134, 0.120, 0.752), (0.110, 0.096, 0.7595), (0.05, 0.04, 0.76))], B, closed=True, cap=True)
    s = [box("slat", (-0.048, -0.0745, 0.10 + 0.0135 * k), (0.048, -0.060, 0.1055 + 0.0135 * k), B, 0.001, role="dynamic") for k in range(34)]; join("slats", s)
    k = lathe("dial", [(0.030, 0), (0.030, 0.005), (0.027, 0.008), (0.023, 0.008), (0.021, 0.004), (0, 0.004)], "metal-silver-satin", 32, role="dynamic"); k.rotation_euler = (math.radians(90), 0, 0); k.location = (0, -0.0655, 0.655)
