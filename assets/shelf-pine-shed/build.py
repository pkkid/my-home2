"""A short board on two bent steel brackets, screwed to the bare studs of the shed. Our own design, for the log book. The origin is the middle of the back, at the underside."""
from famkit import *
W, D, LOW, THICK, STUD = 0.460, 0.225, 0.130, 0.019, 0.206


def build():
    P = [board("board", (-W / 2, -D, LOW), (W / 2, 0, LOW + THICK), "wood-pine-pale", along="x", seed=6, bevel=0.0015, role="dynamic")]
    for x in (-STUD, STUD):
        P.append(bar("bracket", round_corners([(x, -0.0016, 0), (x, -0.0016, LOW - 0.0016), (x, -0.180, LOW - 0.0016)], 0.012), 0.020, 0.0030, "steel-galvanized", across=(1, 0, 0), r=0.0006, ease=0, role="dynamic"))
        P.append(bar("brace", [(x, -0.0030, 0.030), (x, -0.020, 0.034), (x, -0.118, LOW - 0.016), (x, -0.130, LOW - 0.0032)], 0.012, 0.0030, "steel-galvanized", across=(1, 0, 0), r=0.0006, ease=0, role="dynamic"))
        for z in (0.012, 0.100): P.append(screw((x, -0.0031, z), (0, -1, 0), 0.0045, "steel-galvanized"))
    fuse("shelf", P)["role"] = "dynamic"
