"""Bath in the basement: hanging ceiling, and travertine tile up to it in the shower corner, with a white edge."""
from bl.house import *
from bl.house import shell as plain_shell
from lowerkit import tile_ceiling

R = "basement-bath"; F = Z["basement"]; X, Y = -3.650, 2.955; TILE = "tile-travertine"      # where the tile begins on the back and on the right wall


def shell(C):
    a = C.atlas(R); plain_shell(R, a, parts=("floor",)); tile_ceiling(R, R, a, start=(-3.5, 2.1)); done = [R]
    painted(R, a, [(0, X), (1, Y)], lambda c, n: TILE if n[1] < -0.5 and c[0] > X and c[1] > 3.5 or n[0] < -0.5 and c[1] > Y and c[0] > -2.75 else None, shift={TILE: (0, F)})
    x, y, z = -2.692, 3.575, F + ROOMS[R]["ceiling"]
    bars("basement-bath-tile-edges", [((X - 0.016, y - 0.012, F + 0.09), (X, y, z)), ((x - 0.012, Y - 0.016, F + 0.09), (x, Y, z))], TRIM, bevel=0.003, atlas=a)
    baseboards(R, a, 0.09, gaps=[(X - 0.016, y, x, y), (x, Y - 0.016, x, y)]); return done

