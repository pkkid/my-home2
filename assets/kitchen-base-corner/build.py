"""The corner of the base cabinets. x = 0 and y = S are the walls of the room. One leg ends beside the range (y = 0), the other beside the dishwasher (x = S)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

S, D, F = 0.914, 0.600, 0.045                                   # the square, depth of the frames, how far the counter stands out


def turned_front(x0, x1, seed):
    """A framed panel that looks to -Y at x0 to x1, at its place in front of y = 0."""
    return door(x0, x1, 0.116, 0.862, False, seed, stile=0.050)


def build():
    P = []; z0, z1 = 0.100, TOP; y0 = S - D; b = lambda lo, hi, s=0, m=None: P.append(board(lo, hi, m, 0, s))
    # frames at the two ends, sides beside the range and the dishwasher, floor, top, and the backs at the walls
    b((D - T, 0, z0), (D, 0.026, z1), 1); b((S - 0.026, y0, z0), (S, y0 + T, z1), 2); b((D - T, 0.026, z0), (D, y0, 0.128), 3); b((D - T, 0.026, 0.850), (D, y0 + T, z1), 4); b((D, y0, z0), (S - 0.026, y0 + T, 0.128), 5); b((D, y0, 0.850), (S - 0.026, y0 + T, z1), 6); b((D - T, y0, z0), (D, y0 + T, 0.128), 7)
    b((0, 0, z0), (D - T, T, z1), 8); b((S - T, y0 + T, z0), (S, S, z1), 9); b((0, T, z0), (0.006, S, z1), 10); b((0.006, S - 0.006, z0), (S - T, S, z1), 11)
    b((0.006, T, z0), (D - T, S - 0.006, z0 + T), 12); b((D - T, y0 + T, z0), (S - T, S - 0.006, z0 + T), 13)
    b((D - 0.082, 0, 0), (D - 0.070, y0 + 0.082, z0 + 0.0005), 14); b((D - 0.070, y0 + 0.070, 0), (S, y0 + 0.082, z0 + 0.0005), 15)
    # the turning trays
    cx, cy = 0.362, S - 0.362
    for z in (0.123, 0.463): o = lathe("tray", [(0, z), (0.316, z), (0.323, z + 0.004), (0.323, z + 0.034), (0.317, z + 0.036), (0.314, z + 0.034), (0.314, z + 0.012), (0, z + 0.012)], "plastic-shade-gray", segments=48); world_uv(o); o.data.transform(Matrix.Translation((cx - 0.02, cy + 0.02, 0))); P.append(o)
    o = lathe("post", [(0, 0.119), (0.016, 0.119), (0.016, 0.86), (0, 0.86)], "metal-nickel-brushed", segments=16); world_uv(o); o.data.transform(Matrix.Translation((cx - 0.02, cy + 0.02, 0))); P.append(o)
    finish("cabinets", P)
    # the door: two panels in an L. The first is turned to look to +X
    A = turned_front(0.014, y0 - T - 0.0008, 3); A.data.transform(Matrix.Translation((D, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")); B = turned_front(D + T + 0.0008, S - 0.012, 5); B.data.transform(Matrix.Translation((0, y0, 0)))
    pivoted("door-1", [A, B], (D + 0.003, 0.014, 0.49))
    out = [(0.0, 0.0015), (D + F, 0.0015), (D + F, y0 - F), (S - 0.0004, y0 - F), (S - 0.0004, S), (0, S)]
    finish("counter", [top("counter", out), splash((0, 0.0019, TOP + 0.0296), (0.020, S, 1.014)), splash((0.0198, S - 0.020, TOP + 0.0296), (S - 0.0008, S, 1.014))]); move_all(-S / 2, -S / 2)
