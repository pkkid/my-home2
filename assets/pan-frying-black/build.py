"""A frying pan of coated aluminum with a long black handle toward -Y, and a little oil and egg left in it."""
from garagekit import *

from leftovers import crumbs, smear


def build():
    B = "enamel-black-pebble"; p = [turned([(0, 0.0), (0.092, 0.0), (0.096, 0.0010), (0.105, 0.0100), (0.1165, 0.0360), (0.1200, 0.0415), (0.1212, 0.0430), (0.1200, 0.0438), (0.1180, 0.0425), (0.1140, 0.0360), (0.1025, 0.0110), (0.0940, 0.0036), (0, 0.0032)], (0, 0, 0), (0, 0, 1), B, 72, 60)]
    line = [V(q) for q in ((0, -0.112, 0.033), (0, -0.135, 0.038), (0, -0.175, 0.047), (0, -0.235, 0.055), (0, -0.290, 0.055), (0, -0.312, 0.053))]; p.append(pipe(line, [0.0100, 0.0090, 0.0095, 0.0115, 0.0110, 0.0060], "plastic-black-satin", segments=16, squash=(1.0, 0.62)))
    p.append(turned([(0.0052, -0.001), (0.0052, 0.0012), (0.0030, 0.0022), (0, 0.0024)], (0.0, -0.1105, 0.034), (0, 1, 0.3), "steel-galvanized", 14)); fuse("pan", p, "dynamic"); fuse("leftovers", [smear(0.012, 0.010, 0.0034, 0.034, "sauce-soy-dark", 6, 0.0004), *crumbs(10, 0.075, 0.0032, "food-bun-crumb", 7)], "dynamic")
