"""White cooler with a lid, two latches, and a handle."""
from cellarkit import *


def build():
    sheet_of("tub", [rounded(w, d, 0.04, z) for w, d, z in ((0.56, 0.30, 0.0), (0.575, 0.315, 0.006), (0.60, 0.336, 0.27), (0.60, 0.336, 0.285))], "plastic-white", closed=True); sheet_of("lid", [rounded(w, d, 0.045, z) for w, d, z in ((0.600, 0.336, 0.287), (0.617, 0.352, 0.289), (0.619, 0.354, 0.294), (0.619, 0.354, 0.350), (0.610, 0.345, 0.368), (0.585, 0.320, 0.377), (0.54, 0.275, 0.380), (0.3, 0.1, 0.380))], "plastic-white", closed=True, cap=True)
    sheet_of("gap", [rounded(0.598, 0.334, 0.04, z) for z in (0.280, 0.292)], "plastic-gray-shell", closed=True); b = [box("latch", (x - 0.028, -0.1795, 0.225), (x + 0.028, -0.166, 0.320), "plastic-gray-shell", 0.005, role="dynamic") for x in (-0.17, 0.17)]; join("latches", b)
    for s in (-1, 1): box("grip", (s * 0.2975, -0.07, 0.175), (s * 0.309, 0.07, 0.215), "plastic-gray-shell", 0.004, role="dynamic")
