"""Sand filter for the pool: a taupe ball on a foot, with a valve and a gauge on top."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pool-kit"))
from poolkit import *


M = "plastic-filter-taupe"


def build():
    R, c = 0.30, 0.44; ball = [(R * math.cos(a), c + R * 1.08 * math.sin(a)) for a in (math.radians(d) for d in range(-62, 72, 7))]; ball = ball[:9] + [(R + 0.012, c - 0.022), (R + 0.018, c - 0.012), (R + 0.018, c + 0.012), (R + 0.012, c + 0.022)] + ball[10:]
    P = [turned("tank", [(0, c - R * 1.0), *ball, (0.090, c + R * 1.08 * 0.955), (0, c + R * 1.08 * 0.96)], M, 48), turned("foot", [(0, 0), (0.235, 0), (0.240, 0.01), (0.232, 0.05), (0.190, 0.16), (0.176, 0.20), (0, 0.20)], "plastic-black-dull", 40)]
    z = c + R * 1.08 * 0.95; B = "plastic-black-satin"; P += [turned("collar", [(0, z - 0.02), (0.105, z - 0.02), (0.110, z), (0.110, z + 0.026), (0.100, z + 0.034), (0, z + 0.034)], B, 32), turned("valve", [(0, z + 0.03), (0.080, z + 0.03), (0.088, z + 0.05), (0.088, z + 0.12), (0.104, z + 0.128), (0.104, z + 0.150), (0.060, z + 0.165), (0, z + 0.168)], B, 32)]
    for a in (0, 120, 240): q = math.radians(a + 20); P.append(rod("port", [(0.07 * math.cos(q), 0.07 * math.sin(q), z + 0.085), (0.150 * math.cos(q), 0.150 * math.sin(q), z + 0.085)], 0.031, B, 16))
    P.append(bar("handle", [(-0.02, 0, z + 0.182), (0.10, 0, z + 0.182), (0.17, 0, z + 0.178)], 0.030, 0.018, B, across=(0, 1, 0), r=0.006)); P.append(place(turned("gauge", [(0, 0), (0.026, 0), (0.028, 0.006), (0.028, 0.016), (0.024, 0.018), (0, 0.018)], "metal-chrome-brushed", 24), (0, -0.088, z + 0.10), (0, -1, 0.3)))
    P.append(rod("drain", [(0, -0.20, 0.245), (0, -0.27, 0.245)], 0.016, B, 12)); o = fuse("filter", P); o["role"] = "dynamic"; middle([o])
