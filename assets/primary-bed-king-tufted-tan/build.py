"""Platform bed in beige microsuede: a tall padded headboard with buttons and stitched channels, padded rails. The headboard is at +Y."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


C = "suede-beige"; W, B = .99, 1.085


def build():
    f = B - .095; xs = [-.875 + i * .25 for i in range(8)]; low = [-.75 + i * .25 for i in range(7)]; hi, lo = .985, .835
    P = tufted("headboard", (-W, f, .16), (W, B, 1.13), .030, C, [(x, hi) for x in xs] + [(x, lo) for x in low], [((x, 1.125), (x, hi)) for x in xs] + [((x, lo), (x, .60)) for x in low] + [((-.99, hi), (-.875, hi)), ((.875, hi), (.99, hi))], tris=15000)
    P.append(box("board", (-W + .02, B - .020, .10), (W - .02, B - .001, 1.10), "fabric-linen-charcoal", .002))
    for s in (-1, 1):
        P.append(soft.block("rail", (min(s * W, s * (W - .045)), -B + .002, .065), (max(s * W, s * (W - .045)), f + .02, .36), .014, C, step=.12)); world_uv(P[-1])
        for y in (-B + .09, .35): P.append(box("foot", (s * (W - .05) - .025, y - .025, 0), (s * (W - .05) + .025, y + .025, .07), "wood-ebony", .002))
    P.append(soft.block("foot-rail", (-W, -B, .065), (W, -B + .045, .36), .014, C, step=.12)); world_uv(P[-1])
    for i in range(10): y = -B + .12 + i * .205; P.append(box("slat", (-W + .04, y - .035, .300), (W - .04, y + .035, .318), "wood-maple", .002))
    fuse("bed", P)
