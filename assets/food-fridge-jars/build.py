"""Three jars for the top shelf: pickles, salsa, and green olives."""
from groceries import *


def build():
    G = []; P = jar("pickles", "pickles-green", 0.150, 0.0420, (-0.080, 0.0), "plastic-green-tool", G) + jar("salsa", "salsa-red", 0.122, 0.0385, (0.010, -0.006), "plastic-red-gloss", G) + jar("olives", "olives-green", 0.108, 0.0320, (0.0900, -0.012), "foil-gold", G)
    together("jars", P, "dynamic"); together("glass", G, "glass")
