"""Square white enamel tray with straight sides and a rolled rim."""
from famkit import *


def build(): center([round_box("tray", 0.286, 0.286, 0.080, 0.018, 0.0022, "enamel-white-warm", floor=0.002, flare=0.004, rim=0.003, corner=6)])
