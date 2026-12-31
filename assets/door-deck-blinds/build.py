"""The door from the dinette to the deck: white, one tall pane in a raised frame, and blinds between the two sheets of glass, drawn up to the top. It opens into the room, hinges on the right."""
from winkit import *

T = 0.044


def build():
    def make(x0, x1, z0, z1):
        c = (x0 + x1) / 2; g = (c - 0.262, 0.300, c + 0.262, 1.830); bead = [(-0.026, 0), (-0.024, 0.0075), (-0.006, 0.0095), (0.006, 0.006), (0.010, -0.004), (0.011, -0.012)]; d = leaf("door", x0, x1, z0, z1, T, window=g, bead=bead)
        a, b, top = g[0] + 0.012, g[2] - 0.012, g[3] - 0.011; q = [box("b", (a, T / 2 - 0.0065, top - 0.022), (b, T / 2 + 0.0065, top), VINYL, bevel=0.001, role="dynamic")]
        for k in range(16): z = top - 0.024 - k * 0.0030; q.append(box("b", (a + 0.003, T / 2 - 0.0060, z - 0.0016), (b - 0.003, T / 2 + 0.0060, z), VINYL, bevel=0, role="dynamic"))
        z = top - 0.024 - 16 * 0.0030; q.append(box("b", (a + 0.002, T / 2 - 0.0063, z - 0.009), (b - 0.002, T / 2 + 0.0063, z), VINYL, bevel=0.001, role="dynamic")); join("blinds", q).parent = d
        q = [box("s", (b + 0.010, -0.0100, 0.98), (b + 0.024, -0.0050, 1.06), VINYL, bevel=0.002, role="dynamic"), box("s", (b + 0.007, -0.0165, 1.005), (b + 0.027, -0.0090, 1.035), VINYL, bevel=0.0025, role="dynamic")]; join("blind-slide", q).parent = d      # the little handle that moves them
        hardware(d, x0 + 0.066, T, "metal-nickel-antique"); return d
    outside_door("deck-door", True, make); finish()
