"""Pothos on the left end of the top shelf of the ladder shelf. Height 0 is the underside of the pot; its vines fall past the left end of the shelf, so it only fits there."""
from bl.common import *
from potted import *


def build():
    pot("ceramic-white", 0.050, 0.064, 0.115, lip=(0.016, 0.003)); soil(0.100, 0.059, 8); B, S = Green(), Green(); pothos(B, S, 0.102, 0.055, 22, 0.165, 0.088, 21, spread=0.12, low=0.1)
    E = -0.110                                                     # the shelf ends 0.08 left of the pot's middle, the frame a little further
    paths = [[(-0.03, -0.02, 0.104), (-0.07, -0.035, 0.150), (E, -0.05, 0.110), (E - 0.018, -0.06, -0.05), (E - 0.012, -0.055, -0.25), (E - 0.028, -0.065, -0.45), (E - 0.020, -0.06, -0.62), (E - 0.032, -0.07, -0.80)], [(-0.03, 0.02, 0.104), (-0.075, 0.03, 0.155), (E - 0.008, 0.035, 0.100), (E - 0.030, 0.03, -0.08), (E - 0.022, 0.035, -0.24), (E - 0.036, 0.025, -0.42), (E - 0.030, 0.03, -0.55)], [(-0.02, 0.0, 0.104), (-0.08, -0.005, 0.165), (E - 0.018, -0.01, 0.110), (E - 0.055, -0.015, -0.02), (E - 0.050, -0.01, -0.16), (E - 0.062, -0.02, -0.30)], [(-0.01, -0.03, 0.104), (-0.045, -0.075, 0.140), (-0.075, -0.115, 0.085), (E - 0.005, -0.125, -0.03), (E - 0.012, -0.12, -0.20), (E - 0.008, -0.13, -0.36)]]
    for k, p in enumerate(paths): vine(B, S, p, 0.082, 50 + k, face=lambda q, k=k: Vector((-0.75, -0.65 if k != 1 else 0.2, 0.1)))
    B.done("leaves", "leaf-pothos-green"); S.done("vines", "stem-green")
