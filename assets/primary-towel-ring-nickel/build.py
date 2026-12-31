"""Towel ring: a stepped round foot, a short post, and a ring that hangs in it. Wall at y=0. z=0 is the middle of the foot."""
from bl.common import *
from bathkit import *
M = "metal-nickel-brushed"


def build():
    P = [turned("foot", [(.031, 0), (.031, .004), (.028, .007), (.024, .008), (.021, .012), (.012, .018), (.0100, .030), (.0125, .036), (.0125, .046), (.0095, .053), (0, .055)], M, 40, toward=(0, -1, 0))]; r, y = .078, -.041
    P.append(rod("ring", [(r * math.sin(a), y, -.0835 - .007 + r * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 49)], .0045, M, 12, caps=False)); fuse("ring", P, "dynamic")
