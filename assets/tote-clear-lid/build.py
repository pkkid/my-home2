"""Cloudy storage box with a white lid, no label."""
from cellarkit import *


def build():
    W, D, H = 0.42, 0.30, 0.22; rows = [(0.87, 0.0), (0.885, 0.004), (0.90, 0.06), (0.945, H - 0.035), (0.95, H - 0.030)]; body = filled(sheet_of("body", [rounded(W * k, D * (k - 0.015), 0.035, z) for k, z in rows], "plastic-milky-full", closed=True), 0, H)
    lid = sheet_of("lid", [rounded(W * k, D - W * (1 - k), 0.035, z) for k, z in ((0.955, H - 0.034), (0.998, H - 0.032), (1.0, H - 0.028), (1.0, H - 0.014), (0.99, H - 0.009), (0.955, H - 0.007), (0.94, H - 0.0005), (0.90, H), (0.88, H - 0.004), (0.50, H - 0.004))], LIGHT, closed=True, cap=True)
    for s in (-1, 1): box("clip", (s * (W / 2 - 0.004), -0.045, H - 0.060), (s * (W / 2 + 0.0), 0.045, H - 0.016), "plastic-gray-shell", 0.003, role="dynamic")
