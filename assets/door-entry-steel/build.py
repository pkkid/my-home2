"""The steel door between the entry and the garage. It opens into the entry, hinges on the right."""
from winkit import *


def build():
    T = 0.044
    def make(x0, x1, z0, z1): d = leaf("door", x0, x1, z0, z1, T, panels=six(x0, x1)); hardware(d, x0 + 0.066, T, "metal-nickel"); return d
    outside_door("entry-garage-door", True, make, out=Hole("entry-garage-door").half); finish()
