"""Chrome hand shower on a wall arm. Wall at y=0.16, z=0 is the lowest point of the hose. The head sprays toward -y and down."""
from bl.common import *
from bathkit import *

from handshower import handshower


def build(): handshower("metal-chrome-polished", "hose-chrome-ribbed", 0.160, 0.775, [(0.115, 0.774), (0.082, 0.760)], (0.050, 0.700), (-0.098, 0.842), (-0.72, -0.69), 0.0)
