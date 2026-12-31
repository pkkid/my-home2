"""Oil-rubbed bronze hand shower on a short wall arm, with a dark ribbed hose in one long loop. Wall at y=0.11, z=0 is 5.5 cm below the lowest point of the hose, so that it clears the valve."""
from bl.common import *
from bathkit import *

from handshower import handshower


def build(): handshower("metal-bronze-dark", "hose-bronze-ribbed", 0.110, 1.130, [(0.080, 1.129), (0.052, 1.108)], (0.016, 1.000), (-0.045, 1.092), (-0.80, -0.60), 0.055, dark="plastic-black-satin", hose_r=0.0075, spread=0.040, below=0.080)
