"""Gray steel box with a round glass meter, a pipe down into the ground, and two small boxes beside it with a black cable. No figures, no names."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


G, L = "enamel-gray-outdoor", "enamel-white-outdoor"


def build():
    p = [plate("box", 0.30, 0.38, 0.11, G, 0.005), plate("cover", 0.284, 0.364, 0.006, G, 0.004, y=0.110)]; c = (0.025, -0.116, 0.02); D = (0, -1, 0)
    p += [place(turned("collar", [(0.100, -0.002), (0.100, 0.010), (0.092, 0.016), (0.088, 0.030), (0.080, 0.032)], L, 48), c, D), place(turned("face", [(0.080, 0.022), (0, 0.022)], L, 40), c, D)]
    f = [box("window", (-0.040, 0.012, 0.0225), (0.040, 0.032, 0.0235), "plastic-black-matte", 0, role="dynamic"), box("disc", (-0.045, -0.022, 0.0225), (0.045, -0.018, 0.0245), "metal-aluminum-satin", 0, role="dynamic")] + [box("mark", (-0.030 + 0.015 * k, -0.040, 0.0225), (-0.024 + 0.015 * k, -0.036, 0.0230), "plastic-black-matte", 0, role="dynamic") for k in range(5)]; p += [place(o, c, D) for o in f]
    dome = lathe("dome", [(0.081, 0.030), (0.080, 0.055), (0.074, 0.064), (0.045, 0.068), (0, 0.069)], "glass-clear", segments=48, role="glass"); smooth(dome, 40); place(dome, c, D)
    p.append(place(turned("hub", [(0.036, 0), (0.036, 0.020), (0.030, 0.024)], G, 28), (0.03, -0.055, -0.189), (0, 0, -1))); p.append(rod("pipe", [(0.03, -0.055, -0.19), (0.03, -0.055, -1.22)], 0.030, G, 20)); p += [box("strap", (-0.015, -0.090, z), (0.075, 0, z + 0.022), G, 0.003, role="dynamic") for z in (-0.42, -0.86)]
    p += [plate("small", 0.10, 0.13, 0.06, G, 0.004, at=(0.255, -0.215)), plate("small lid", 0.106, 0.136, 0.006, G, 0.004, at=(0.255, -0.215), y=0.060), plate("phone", 0.19, 0.21, 0.075, G, 0.028, at=(0.445, -0.255), corner=6), plate("phone lid", 0.17, 0.19, 0.012, G, 0.024, at=(0.445, -0.250), y=0.075, corner=6)]
    p.append(rod("cable", bend([(0.45, -0.020, -0.355), (0.45, -0.018, -0.60), (0.445, -0.016, -0.90), (0.445, -0.016, -1.21)], 3), 0.008, "plastic-black-satin", 8)); p.append(rod("link", [(0.145, -0.04, -0.205), (0.21, -0.04, -0.205)], 0.012, G, 10))
    for x, z in ((-0.13, 0.17), (0.13, 0.17), (-0.13, -0.17), (0.13, -0.17)): p += screw((x, -0.116, z), D, 0.005, "metal-aluminum-satin")
    settle([fuse("meter", p), dome])
