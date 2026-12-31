"""Hall bath: white subway tile to the ceiling around the tub, a tiled pipe wall at its front end, teal paint elsewhere. Not filmed: laid out from the plan."""
from bl.house import *

R = "hall-bath"; F = Z["upper"]; TILE = "tile-subway-white"; X0, X1, Y0, Y1 = -4.006, -3.250, 3.587, 3.900; END = -3.215          # the pipe wall, and where the tile ends on the back wall


def shell(C):
    a = C.atlas(R); f = finish(R); top = F + ROOMS[R]["ceiling"]; mesh_of(f"{R}-ceiling", faces("ceiling", R), f["ceiling"], atlas=a); painted(R, a, [], lambda c, n: None, ("floor",))
    painted(R, a, [(0, END)], lambda c, n: TILE if n[0] > .5 and c[0] < X0 + .02 or n[1] < -.5 and c[0] < END else None, shift={TILE: (0, F)})
    bars(f"{R}-pipe-wall", [((X0 + .0005, Y0 + .0005, F + .0005), (X1, Y1, top - .0005))], TILE, bevel=.0015, atlas=a)
    bars(f"{R}-tile-edge", [((END - .004, Y1 + 1.468, F), (END + .010, 5.3765, top))], TRIM, bevel=.003, atlas=a)      # clear of the wall, or it catches light from the bath behind it
    return [R]
