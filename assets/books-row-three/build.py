"""Three novels standing upright, the last one leaning on the others. Their left side rests against a wall or a bookend."""
import math
from bl.common import *
from book import book, covers


def build():
    parts, x = [], 0.0
    for key, y in (("heron", 0.004), ("ferry", 0.0), ("cedar", 0.006)):
        h, w, t = covers.BOOKS[key][:3]; o = book(key)
        if key == "cedar": a = math.radians(-4.5); o.data.transform(Matrix.Translation((x + 0.0008 + 0.0158, 0, 0)) @ Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((t / 2, y, 0)))
        else: o.data.transform(Matrix.Translation((x + t / 2, y, 0))); x += t + 0.0006
        parts.append(o)
    o = join("books", parts); lo = [min(v.co[i] for v in o.data.vertices) for i in range(3)]; hi = [max(v.co[i] for v in o.data.vertices) for i in range(3)]
    o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
