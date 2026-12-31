"""The pantry in the laundry passage: two narrow white leaves with two panels each and nickel pulls where they meet."""
from openkit import *

W, TOP, T, X = 0.82, 2.07, 0.035, 0.3955


def build():
    door_frame(-W / 2, W / 2, TOP, THIN, T, split=False); w = X - 0.0015
    for name, s in (("leaf-left", 1), ("leaf-right", -1)):
        a, b = sorted((s * 0.0015, s * w)); g = [(a + 0.075, 0.150, b - 0.075, 0.930), (a + 0.075, 1.060, b - 0.075, TOP - 0.125)]
        d = leaf(name, a, b, 0.010, TOP - 0.0155, T, panels=g); x = s * (w - 0.034); z = 1.02; parts = [tube("p", [Vector((x, -0.026, z + k)) for k in (-0.058, 0, 0.058)], [0.0048, 0.0048, 0.0048], "metal-nickel-brushed", segments=14, role="dynamic")]
        parts += [spun([(0, 0.028), (0.0042, 0.028), (0.0042, 0.005), (0.0062, 0.002), (0.0066, 0)], x, 0.0, z + k, -1, "metal-nickel-brushed", 16) for k in (-0.045, 0.045)]; join(f"pull-{name[5:]}", parts).parent = d
        hinges(f"hinge-{name[5:]}", d, 0.0, s, (0.22, 1.03, 1.86), "metal-nickel-brushed", T, f"jamb-hinges-{name[5:]}", (-s * X, -THIN, 0), 0.076); hang(d, -s * X, -THIN)
    finish()
