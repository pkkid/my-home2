"""Round dark cherry side table in two tiers on three turned posts."""
from shapes import *
W = "wood-cherry-umber"


def build():
    for z, r, s in ((.575, .255, 1), (.170, .205, 4)): slab("tier", [(r * math.cos(a), r * math.sin(a)) for a in (2 * math.pi * k / 72 for k in range(72))], z, z + .025, W, edge=.007, strips=[-r * .47, .004, r * .43], seed=s, steps=3)
    p = []
    for k in range(3):
        a = 2 * math.pi * k / 3 + .5; prof = [(0, 0), (.011, 0), (.015, .006), (.017, .020), (.012, .034), (.013, .050), (.016, .100), (.017, .165), (.017, .200), (.020, .206), (.020, .214), (.014, .220), (.011, .240), (.018, .300), (.0205, .370), (.018, .440), (.012, .500), (.011, .520), (.018, .527), (.018, .540), (.014, .548), (.017, .576), (0, .576)]; o = turned("post", prof, W, segments=18, angle=45, role="shell"); o.data.transform(Matrix.Translation((.168 * math.cos(a), .168 * math.sin(a), 0))); world_uv(o); p.append(o)
    fuse("posts", p)
