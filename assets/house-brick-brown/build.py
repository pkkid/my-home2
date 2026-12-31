"""Large brick house of one and a half stories with a red brown roof, seen between the pines."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from housekit import *


def build():
    b = Builder("brick-red-mixed", "shingle-architectural-brown", 21); x0, x1, y0, y1, eave, roof = -7.6, 7.6, -5.4, 5.4, 3.0, (0.62, 0.45); F = b.sides(x0, x1, y0, y1)
    front = [b.garage(F["front"], -6.9, -2.0, 0.06, 2.2), b.door(F["front"], 0.2, 0.40, "wood-chestnut-dark", lites=3), b.window(F["front"], 3.0, 0.95, 1.5, 1.45, (4, 3), "curtains", kind="one"), b.window(F["front"], 5.9, 0.95, 0.95, 1.45, look="curtains")]
    left = [b.window(F["left"], a, 1.0, 0.95, 1.42, look=l) for a, l in ((-3.3, "curtains"), (0.2, "shade"), (3.3, "curtains"))]; right = [b.window(F["right"], a, 1.0, 0.95, 1.42, look="curtains") for a in (-2.6, 2.6)]
    b.body(x0, x1, y0, y1, eave, dict(front=front, left=left, right=right), roof); r = b.gable(x0, x1, y0, y1, eave, *roof)
    b.steps(-0.7, 1.1, y0, 0, 0.38, CONCRETE, 0.32, 1.2); b.lantern(F["front"], -0.55, 1.95); b.lantern(F["front"], -1.7, 1.95); b.chimney(2.6, 3.6, 0.6, 1.3, 4.6, r + 0.8); b.make()
