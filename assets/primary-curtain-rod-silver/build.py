"""Slim silver curtain rod with ball ends on three small brackets. Origin: middle of the rod. The wall is 78 mm behind."""
from bl.common import *
from bathkit import *
M, L, B = "metal-nickel-brushed", 2.16, .078


def build():
    e = L / 2 - .040; P = [rod("rod", [(-e, 0, 0), (0, 0, 0), (e, 0, 0)], .0065, M, 16)]
    for s in (-1, 1): P.append(turned("end", [(.0065, 0), (.0100, .001), (.0100, .006), (.0060, .009), (.0060, .013), (.0125, .018), (.0155, .026), (.0125, .034), (.006, .039), (0, .040)], M, 24, at=(s * e, 0, 0), toward=(s, 0, 0)))
    for x in (-.99, 0, .99): P += [box("plate", (x - .008, B - .003, -.030), (x + .008, B, .022), M, .001), rod("arm", [(x, B - .002, -.012), (x, .020, -.014), (x, 0, -.0105)], .0038, M, 10), rod("cup", [(x - .005, 0, 0), (x + .005, 0, 0)], .0085, M, 16)]
    fuse("rod", P)
