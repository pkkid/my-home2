"""Great room: the plant shelf over the study is painted like the walls around it, on top and at its closed end."""
from bl.house import *


def shell(C):
    room = "great-room"; f = finish(room); teal = f["walls"]["front"]; mesh_of(f"{room}-ceiling", faces("ceiling", room), f["ceiling"], atlas=room); t = faces("floor", room); high = t[:, :, 2].mean(1) > 1
    mesh_of(f"{room}-floor", t[~high], f["floor"], atlas=room)
    if high.any(): mesh_of(f"{room}-shelf", t[high], teal, atlas=room)
    painted(room, room, [], lambda c, n: teal if c[0] > 3 and c[2] > 2.6 and c[1] < 2.6 else None); baseboards(room, room, .13); return [room]
