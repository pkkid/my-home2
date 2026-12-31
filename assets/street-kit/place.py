#!/usr/bin/env python3
"""Writes layout.json: where everything of the street stands, with heights from the land. The size of each comes from its asset.json.

    .tools/blender/blender -b --factory-startup -P assets/street-kit/place.py"""
import json, math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[1] / "pipeline")]
from ground import NEAR, bend, land
from poles import AT, LINE
items = []
def put(id, asset, x, y, turn=0, z=None, **more): items.append(dict(id=id, asset=asset, mount=[round(x, 3), round(y, 3), round(land(x, y) if z is None else z, 3)], rotation=turn, size=json.loads((HERE.parent / asset / "asset.json").read_text())["size"], **more))
for i, a in (("road", "street-road"), ("lawns", "street-lawns"), ("drives", "street-drives"), ("wires", "street-wires")): put(f"street-{i}", a, 0, 0, 0, 0.0)
put("house-blue", "house-colonial-bluegray", -12, -34, 180, land(-12, -30.1)); put("house-butter", "house-gable-butter", 9, -36, 180, land(7, -31.8)); put("house-red", "house-gambrel-red", 27, -33, 180, land(26, -29.4)); put("house-white", "house-ranch-white", -24.9, 3, 0, land(-24.9, -1.7)); put("house-cream", "house-cape-cream", 34, 4, 0, land(34, -2.6))
for k, x in enumerate(AT): put(f"utility-pole-{k + 1}", "utility-pole-wood", x, LINE + bend(x), 180, land(x, LINE))
put("fence-street-1", "fence-wood-dogear", -1.42, -33.6, 180); put("fence-street-2", "fence-wood-dogear", -22.7, -33.6, 180); put("fence-street-3", "fence-wood-dogear", -30.1, -33.6, 180); put("fence-street-4", "fence-wood-dogear", 36.3, -33.6, 180); put("hedge-street-1", "hedge-low-clipped", 23.7, -25.5, 180); put("hedge-street-2", "hedge-low-clipped", 30.3, -25.5, 180)
def beside(id, asset, x, y, turn):                       # along the side of a yard: it follows the slope, which only falls toward the woods
    w = json.loads((HERE.parent / asset / "asset.json").read_text())["size"][0]; a, b = land(x, y - w / 2), land(x, y + w / 2); put(id, asset, x, y, turn, (a + b) / 2, roll=round(math.degrees(math.atan2(a - b, w)) * (1 if turn == 90 else -1), 2))
# The far sides of the neighbors' yards. Visitors may walk and mow up to here (`beside` in house/layout/street.json)
for k in range(4): beside(f"fence-left-{k + 1}", "fence-wood-dogear", -36.4, 21.05 - 7.4 * k, 90); beside(f"fence-right-{k + 1}", "fence-wood-dogear", 43.6, 15.2 - 7.4 * k, 270)
put("fence-left-back", "fence-wood-dogear", -32.7, 24.75, 0); put("fence-right-back-1", "fence-wood-dogear", 39.9, 18.9, 0); put("fence-right-back-2", "fence-wood-dogear", 32.5, 18.9, 0)
for k in range(2): beside(f"hedge-left-{k + 1}", "hedge-low-clipped", -36.4, -7.65 - 5.25 * k, 90)
for s, x in (("left", -34.1), ("right", 40.3)):
    for k in range(2): put(f"hedge-street-{s}-{k + 1}", "hedge-low-clipped", x, -26.35 - 5.25 * k, 90)      # the sides of the front yards across the road
(HERE / "layout.json").write_text("{\"items\": [\n" + ",\n".join(json.dumps(i) for i in items) + "\n]}\n"); print((HERE / "layout.json").read_text())
