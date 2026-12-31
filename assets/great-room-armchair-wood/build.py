"""Open armchair of dark wood: sides that sweep from the back post over the arm into the front leg, padded inside, a thick seat cushion and a loose back in cream diamond cloth."""
import loungekit as lk
from shapes import *
F, W = "fabric-diamond-cream", "wood-espresso"


def build():
    wood = []; cloth = []
    for s in (-1, 1):
        x = s * .345
        arm = bend([(x, -.335, 0), (x, -.342, .12), (x, -.352, .34), (x, -.375, .50), (x, -.392, .565), (x, -.375, .607), (x, -.330, .618), (x, -.18, .604), (x, .02, .610), (x, .17, .660), (x, .26, .760), (x, .322, .905)], 5)
        rear = bend([(x, .385, 0), (x, .345, .16), (x, .310, .36), (x, .290, .58), (x, .300, .74), (x, .330, .905)], 5)
        for k, (line, t) in enumerate(((arm, .036), (rear, .040))): o = ribbon("side", line, .056, t, W, bevel=.005); wood.append(ground(o))
        wood.append(board("rail", (x - .024, -.345, .205), (x + .024, .325, .285), W, "y", .004, 3 + s)); cloth.append(lk.pad("panel", (x - .021, -.335, .270), (x + .021, .290, .585), .015, F, 500, puff=.006, soft_=.002, seed=5 + s, shape=lambda p: Vector((p.x, p.y, p.z + .10 * max(0, (p.y - .05) / .24) ** 2 * max(0, (p.z - .4) / .18)))))
    wood += [board("front", (-.320, -.350, .195), (.320, -.318, .285), W, "x", .004, 7), board("back", (-.320, .285, .195), (.320, .320, .285), W, "x", .004, 9), board("top", (-.320, .298, .862), (.320, .330, .912), W, "x", .008, 11)]; fuse("frame", wood)
    cloth.append(lk.pad("rear", (-.317, .270, .28), (.317, .312, .870), .015, F, 600, puff=.006, soft_=.003, shape=lambda p: Vector((p.x, p.y + .05 * ((p.z - .55) / .32) ** 2 * (p.z > .55), p.z)))); cloth.append(lk.pad("deck", (-.317, -.32, .24), (.317, .28, .292), .008, F, 200)); join("panels", cloth)
    c = lk.seat(-.312, .312, -.385, .255, .290, .445, F, 2800, crown=.035, seed=5, slack=.03, welt=.0045, wrinkle=.004) + lk.back(0, .300, .470, .125, (.150, .435), 14, F, 2800, seed=5, puff=.05, slack=.045, welt=.0042, wall=.285)
    for i, o in enumerate(c): o.name = f"c-{i}"
    join("cushions", c)
