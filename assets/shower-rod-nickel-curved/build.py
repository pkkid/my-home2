"""Brushed nickel shower rod, 1.48 m between the walls, slightly bowed toward the room (+y), a round flange at each end. Its middle line is at y=0, z=0.015."""
from bl.common import *
from bathkit import *

N = "metal-nickel-brushed"; W, R = 1.48, 0.0125; Z = 0.015


def build():
    pts = [(-W / 2 + 0.004 + (W - 0.008) * i / 24, 0) for i in range(25)]; pts = [(x, -0.012 + 0.030 * (1 - (2 * x / W) ** 2)) for x, _ in pts]; bar = rod("bar", [(x, y, Z) for x, y in pts], R, N, 20, role="shell", caps=False)
    ends = [turned("flange", [(0.0310, 0.0), (0.0315, 0.0030), (0.0305, 0.0060), (0.0270, 0.0085), (0.0210, 0.0115), (0.0172, 0.0165), (0.0158, 0.0240), (0.0158, 0.0330), (0.0148, 0.0345), (0.0124, 0.0346)], N, segments=36, at=(s * W / 2, -0.012, Z), toward=(-s, 0.08, 0)) for s in (-1, 1)]; fuse("rod", [bar] + ends, "shell")
