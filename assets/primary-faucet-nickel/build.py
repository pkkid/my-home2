"""Faucet with one hole: a bell-shaped body, a spout that bends forward, and one lever on top. Origin: middle of the foot on the counter."""
from bl.common import *
from bathkit import *
C = "metal-nickel-brushed"


def build():
    body = turned("body", [(.0255, 0), (.0260, .002), (.0245, .006), (.0215, .012), (.0190, .030), (.0180, .060), (.0185, .090), (.0200, .112), (.0195, .122), (.0165, .128), (0, .129)], C, 40)
    P = spline([(0, -.008, .075), (0, -.030, .100), (0, -.058, .117), (0, -.088, .119), (0, -.110, .106), (0, -.1165, .090)], 20, closed=False); spout = rod("spout", P, [float(r) for r in np.interp(np.linspace(0, 1, 20), [0, .3, .8, 1], [.0150, .0120, .0105, .0112])], C, 20, angle=60); tip = turned("mesh", [(0, .0006), (.0088, .0006)], "rubber-black", 16, at=P[-1], toward=Vector(P[-1]) - Vector(P[-2]))
    fuse("body", [body, spout, tip], "dynamic"); cap = turned("cap", [(.0165, .1285), (.0185, .130), (.0190, .138), (.0165, .147), (.0095, .152), (0, .1535)], C, 32); bar = sweep("bar", [(0, .002, .146), (0, .012, .157), (0, .026, .170), (0, .042, .182), (0, .050, .187)], [oval(a, c, 14, p=2.5) for a, c in ((.0080, .0065), (.0070, .0050), (.0068, .0036), (.0074, .0030), (.0045, .0016))], C, side=(1, 0, 0), angle=60)
    pivot(fuse("lever", [cap, bar], "dynamic"), (0, 0, .129))
