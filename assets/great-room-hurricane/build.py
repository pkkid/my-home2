"""Tall hurricane glass on a clear stem, with a thick ivory candle on a dark dish inside."""
from shapes import *


def build():
    g = turned("glass", [(.0580, 0), (.0600, .003), (.0560, .008), (.0300, .016), (.0220, .030), (.0230, .080), (.0300, .130), (.0520, .160), (.0670, .185), (.0720, .220), (.0730, .300), (.0770, .370), (.0880, .418), (.0885, .420)], "glass-clear", 40, angle=60, role="glass")
    d = turned("dish", [(0, .176), (.030, .176), (.0600, .180), (.0640, .186), (.0640, .190), (.0560, .187), (0, .186)], "metal-bronze-dark", 36); r = .0400
    c = turned("candle", [(0, .186), (r, .186), (r, .270), (r - .002, .2745), (r - .008, .2760), (r - .016, .2715), (.006, .2660), (0, .2655)], "wax-ivory", 32); w = rod("wick", [(0, 0, .265), (.001, 0, .274), (.004, 0, .281)], .0010, "plastic-black-matte", 6); fuse("candle", [d, c, w])
