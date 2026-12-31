"""A low white house of one story: a wide window with panes, a chimney in the middle, and a garage under the same roof."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from housekit import *


def build():
    b = Builder("siding-lap-white", "shingle-architectural-charcoal", 12); x0, x1, y0, y1, eave, roof = -6.4, 6.4, -4.6, 4.6, 2.85, (0.36, 0.45); F = b.sides(x0, x1, y0, y1); sh = "paint-5c6f7c"; mid = 1.15
    front = [b.garage(F["front"], -5.85, -3.35, 0.06, 2.12), b.door(F["front"], -1.55, 0.45, "paint-5c6f7c", lites=3), b.window(F["front"], mid, 0.98, 1.60, 1.42, (4, 3), "curtains", kind="one"), b.window(F["front"], mid - 1.29, 0.98, 0.60, 1.42, (2, 2), "curtains"), b.window(F["front"], mid + 1.29, 0.98, 0.60, 1.42, (2, 2), "curtains"), b.window(F["front"], 4.85, 1.20, 1.0, 1.20, look="night", shutters=sh)]
    right = [b.window(F["right"], a, u, w, h, look=l) for a, u, w, h, l in ((-3.1, 1.20, 0.95, 1.20, "curtains"), (-0.2, 1.55, 0.62, 0.85, "shade"), (2.0, 1.20, 0.95, 1.20, "night"))]; left = [b.window(F["left"], 1.8, 1.20, 0.9, 1.20, look="shade")]
    b.body(x0, x1, y0, y1, eave, dict(front=front, right=right, left=left), roof); r = b.gable(x0, x1, y0, y1, eave, *roof)
    for G in (F["right"], F["left"]): b.casing(G, -0.25, 0.25, 3.55, 4.10, 0.07, sill=False, head=False, foot=True); b.flat(DARK, [G(*p) for p in ((-0.25, 3.55, 0.002), (0.25, 3.55, 0.002), (0.25, 4.10, 0.002), (-0.25, 4.10, 0.002))]); [b.flat(TRIM, [G(*p) for p in ((-0.25, z, 0.018), (0.25, z, 0.018), (0.25, z + 0.05, 0.005), (-0.25, z + 0.05, 0.005))]) for z in (3.56 + 0.077 * i for i in range(7))]      # vents in the gables
    G = F["right"]; b.block(G, 2.3, 2.95, -0.02, 0.24, -0.02, 0.01, TRIM, "b"); b.flat(DARK, [G(*p) for p in ((2.34, 0.02, 0.012), (2.91, 0.02, 0.012), (2.91, 0.20, 0.012), (2.34, 0.20, 0.012))])      # a cellar window
    b.block(F["front"], -0.55, x1 - 0.1, 0.30, 0.86, 0, 0.09, BRICK); b.block(F["front"], -0.58, x1 - 0.1, 0.86, 0.91, 0, 0.12, CONCRETE); b.block(F["front"], -0.55, x1 - 0.1, -0.5, 0.30, -0.015, 0.09, BRICK, "bt")      # low brick under the windows
    b.steps(-2.45, -0.65, y0, 0, 0.42, CONCRETE, 0.32, 1.25); b.rail((-0.72, y0), (-0.72, y0 - 1.22), 0.42, 0.88, 0.13, BLACK); b.lantern(F["front"], -0.82, 2.0); b.lantern(F["front"], -3.02, 1.95); [b.spout(x, y0, s, -1, eave, 0.45, 0.0) for x, s in ((x0, 1), (x1, -1))]; b.spout(x1, y1, -1, 1, eave, 0.45, 0.0)
    b.chimney(-0.5, 0.45, 0.5, 1.1, 3.8, r + 0.70); b.box((3.35, 1.2, 4.0), (3.45, 1.3, r + 0.02), TRIM); b.make()
