"""Board of reclaimed planks with black clips that hold small landscape prints. The real one carries family photos and lettering, which are left out. Wall at y=0, origin in the middle."""
import importlib.util
from shapes import *
spec = importlib.util.spec_from_file_location("kit", ROOT / "assets/art-kit/kit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)
A = {"field": (3, 3, 289, 289), "hill": (295, 3, 534, 183), "rocks": (540, 3, 651, 166), "dune": (294, 190, 464, 303), "shore": (469, 190, 686, 347)}


def build():
    w = []; r = random.Random(3); n = 7; h = .60 / n; mats = ("wood-plank-rustic", "wood-whitewash", "wood-weathered-umber", "wood-whitewash", "wood-plank-rustic", "wood-whitewash", "wood-weathered-umber")
    for i in range(n): z = .30 - (i + 1) * h; w.append(board("plank", (-.30 + r.uniform(-.004, .002), -.030 - r.uniform(0, .003), z + .001), (.30 + r.uniform(-.002, .004), -.014, z + h - .001), mats[i], "x", .0015, i))
    for x in (-.2, .2): w.append(board("batten", (x - .025, -.014, -.28), (x + .025, 0, .28), "wood-weathered-umber", "z", .001, 9))
    fuse("planks", w); p = []
    for k, (x, z, W, H, tilt, key) in enumerate(((-.185, .150, .105, .145, 2, "rocks"), (-.010, .195, .150, .112, -3, "hill"), (.185, .150, .112, .150, 1, "rocks"), (-.010, .030, .165, .125, 2, "shore"), (-.200, -.060, .100, .145, -1, "field"), (.190, -.045, .165, .115, 2, "dune"), (.0, -.170, .165, .125, 0, "field"), (.205, -.205, .110, .130, -2, "shore"))):
        x0, y0, x1, y1 = A[key]; a = W / H; u, v = x1 - x0 - 4, y1 - y0 - 4; cw, ch = (u, u / a) if u / a < v else (v * a, v); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; o = kit.picture("print", W - .008, H - .008, .0348, "print-small-landscapes", box_=((-W / 2 + .004, -H / 2 + .004, W / 2 - .004, H / 2 - .004), ((cx - cw / 2) / 686, 1 - (cy + ch / 2) / 350, (cx + cw / 2) / 686, 1 - (cy - ch / 2) / 350)))
        q = [o, box("paper", (-W / 2, -.0346, -H / 2), (W / 2, -.0338, H / 2), "paper-white-roll", 0), box("clip", (-.016, -.040, H / 2 - .010), (.016, -.031, H / 2 + .006), "metal-black-powder", .0015), rod("loop", [(-.008, -.037, H / 2 + .005), (-.010, -.038, H / 2 + .020), (0, -.038, H / 2 + .026), (.010, -.038, H / 2 + .020), (.008, -.037, H / 2 + .005)], .0011, "metal-black-powder", 5)]
        for s in q: s.data.transform(Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(tilt), 4, "Y"))
        p += q
    fuse("prints", p)
