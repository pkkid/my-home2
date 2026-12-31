#!/usr/bin/env python3
"""Proposes trees and shrubs around the street and writes trees.json: kind, height, and place in house coordinates. Nothing is grown here.

    .tools/blender/blender -b --factory-startup -P assets/street-kit/trees.py

near: worth a grown plant. far: a flat card will do."""
import json, pathlib, random, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1] / "pipeline")]
from ground import bend, land
near, far, rnd = [], [], random.Random(12)
def add(to, kind, x, y, h): to.append(dict(kind=kind, at=[round(x, 1), round(y + bend(x), 1), round(land(x, y), 2)], height=round(h, 1)))
for k, x, y, h in (("red maple", -2.4, -28.0, 12.5), ("red maple", -23.4, -27.8, 11), ("sugar maple", 35.2, -27.4, 13), ("oak", 45.5, -27.6, 15), ("oak", -36, -28, 15), ("crabapple in flower", 30.6, -27.0, 4.2), ("dogwood in flower", -6.6, -26.7, 4.0), ("Norway spruce", -24.5, -38.5, 15), ("hemlock", -21.4, -40.5, 13), ("Norway spruce", -1.0, -40, 16), ("hemlock", 17.6, -42.5, 13), ("white pine", 35.5, -38.5, 17), ("arborvitae", 16.9, -31.6, 3.6), ("arborvitae", -4.4, -32.6, 3.4), ("red maple", 44.5, -9.0, 13), ("Norway spruce", 27.0, 12.5, 14), ("sugar maple", -34.6, -9.5, 13), ("hemlock", -16.0, 10.5, 13)): add(near, k, x, y, h)
for k, x, y, h in (("boxwood", -6.2, -29.6, .8), ("azalea, pink", -7.5, -29.6, .9), ("boxwood", -12.4, -29.6, .8), ("azalea, white", -13.6, -29.6, .9), ("hydrangea", 11.8, -30.7, 1.1), ("spirea", 13.3, -30.7, .8), ("holly", 15.0, -30.7, 1.4), ("rhododendron", 23.0, -28.6, 1.3), ("boxwood", 24.6, -28.6, .8), ("boxwood", 29.2, -28.6, .8), ("rhododendron", 31.0, -28.6, 1.3), ("spirea", -19.8, -2.3, .8), ("yew, clipped", -21.8, -2.3, .9), ("azalea, pink", -23.8, -2.3, .8), ("holly", 30.0, -3.2, 1.3), ("boxwood", 31.8, -3.2, .8), ("boxwood", 36.2, -3.2, .8), ("azalea, pink", 38.1, -3.2, 1.0)): add(near, k, x, y, h)
def row(x0, x1, step, y0, y1, h0, h1, kinds):
    x = x0
    while x < x1: add(far, rnd.choice(kinds), x + rnd.uniform(-0.3, 0.3) * step, rnd.uniform(y0, y1), rnd.uniform(h0, h1)); x += step * rnd.uniform(0.8, 1.2)
leafy, mixed = ("maple", "oak", "birch"), ("maple", "oak", "white pine", "hemlock", "maple")
row(-118, 118, 3.4, -50, -45, 13, 18, mixed); row(-122, 122, 3.6, -58, -52, 17, 21, mixed); row(-120, 120, 3.0, -46, -43.5, 3.5, 7, ("young maple", "young beech", "shrubs"))      # the wood behind the houses, closed at the bottom
for s in (-1, 1): a, b = (52, 122) if s > 0 else (-122, -44); row(a, b, 8, -30, -27.5, 12, 16, leafy); row(a - 3 * s, b, 7.5, -13, -10.5, 11, 15, leafy); row(a, b, 5, -41, -33, 12, 17, mixed); row(a, b, 6, -6, 3, 12, 17, mixed)      # along the road, where it bends out of sight
for y in range(-6, 44, 6): [row(a, b, 5.5, y - 2, y + 2, 12, 18, mixed) for a, b in ((-72, -36), (45, 80))]                                                    # beyond the two houses at the sides
low = ("young maple", "young beech", "shrubs")                       # closed at the bottom there too, so that no sky shows between the trunks
for a, b in ((-122, -52), (62, 122)): row(a, b, 3.2, 2, 7, 3.5, 6.5, low); row(a, b, 3.6, 10, 16, 4, 7, low)
row(-78, -32, 3.4, 40, 46, 4, 7, low); row(42, 84, 3.4, 40, 46, 4, 7, low)
for y in range(-6, 44, 3): [add(far, rnd.choice(low), s + rnd.uniform(-1.5, 1.5), y + rnd.uniform(-1, 1), rnd.uniform(3.5, 7)) for s in (-54, -60, 62, 69)]
for s in (-119, 119): [add(far, rnd.choice(mixed if k % 2 else low), s + rnd.uniform(-2, 2), y, rnd.uniform(13, 17) if k % 2 else rnd.uniform(4, 6.5)) for k, y in enumerate(range(-34, 0, 2)) if abs(y + 20.1) > 5.5]
(HERE / "trees.json").write_text("{\"about\": \"Proposed trees and shrubs, written by trees.py. at: the foot, in house coordinates\",\n\"near\": [\n" + ",\n".join(json.dumps(t) for t in near) + "\n],\n\"far\": [\n" + ",\n".join(json.dumps(t) for t in far) + "\n]}\n"); print(len(near), "near", len(far), "far")
