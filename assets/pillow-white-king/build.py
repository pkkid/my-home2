"""White king pillow in a plain percale case, standing on its long edge and leaning against the wall behind the bed."""
from bl.common import *
from pillow import pillow


def build(): pillow("pillow", .86, .50, "fabric-percale-white", 3800, lean=20, fat=.25, seed=8, loose=.090, slump=.42, step=.0080, gravity=2.5, bend=.015, hold=.009, twist=-.08)
