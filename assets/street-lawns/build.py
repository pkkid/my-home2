"""The lawns across the road and beyond both sides of our yard. In house coordinates. They meet the yard exactly at x -30 and 30."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from ground import *


def build():
    grid = lambda xs, ys: [(x, y) for x in xs for y in ys]; far = [-125, -112, -100, -88, -76, -64, -54, -45, *range(-40, 50, 4), 50, 58, 66, 76, 88, 100, 112, 125]
    sheet("lawn-across", [(x, FAR + 0.25) for x in far] + [(x, -78) for x in far[::-1]], land, ("ground-lawn",), spots=grid([x + 0.01 for x in far[1:-1]], (-25.2, -27.2, -29.2, -30.0, -32.8, -37, -43, -50, -60, -70)))
    rows = [round(Y0 + C * k, 4) for k in range(len(WEST)) if Y0 + C * k > NEAR + 0.01]
    for name, X in (("lawn-left", [-125, -105, -85, -68, -54, -45, -38, -33, -30]), ("lawn-right", [30, 33, 38, 45, 52, 62, 74, 88, 105, 125])):
        inner = [(X[-1] if X[-1] < 0 else X[0], y) for y in [NEAR] + rows]; outer = [(X[0] if X[0] < 0 else X[-1], y) for y in (NEAR, *rows[4::8], rows[-1])]; top = [(x, rows[-1]) for x in X[1:-1]]; low = [(x, NEAR) for x in X[1:-1]]
        P = low + inner + top[::-1] + outer[::-1] if X[-1] < 0 else low[::-1] + inner + top + outer[::-1]
        sheet(name, P, land, ("ground-lawn",), spots=grid([x + 0.01 for x in X[1:-1]], rows[2:-1:4]))
