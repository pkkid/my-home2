"""An open box under the front wall cabinets. The wall tile shows at the back."""
from cabinetry import *


def build():
    w, f, b, h = 0.305, -0.136, 0.156, 0.335
    P = [board((s * w if s < 0 else w - 0.018, f, 0.0195), (-w + 0.018 if s < 0 else w, b, h), bevel=0.0012, seed=s + 2) for s in (-1, 1)] + [board((-w, f - 0.0237, 0), (w, b, 0.02), bevel=0.003, seed=4), board((-w + 0.0175, f, h - 0.012), (w - 0.0175, b, h), bevel=0.0008, seed=5)]
    finish("cubby", P); t = tiles(-w + 0.0175, w - 0.0175, 0.0195, h - 0.0115, b - 0.008, 1.014 - 1.365); t.name = "backsplash"
