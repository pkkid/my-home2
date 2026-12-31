"""Six low drinking glasses in two rows, for the back of a cupboard."""
from garagekit import *


def build():
    prof = [(0, 0.0014), (0.0290, 0.0014), (0.0315, 0.0), (0.0345, 0.0012), (0.0360, 0.0055), (0.0385, 0.0880), (0.0379, 0.0896), (0.0370, 0.0885), (0.0342, 0.0150), (0.0305, 0.0120), (0, 0.0115)]
    o = fuse("glasses", [turned(prof, (x, y, 0), (0, 0, 1), "glass-clear", 36, 60, role="glass") for x in (-0.085, 0, 0.085) for y in (-0.0425, 0.0425)], "glass")
