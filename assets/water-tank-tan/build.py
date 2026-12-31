"""Tall tan water tank with a gray lid."""
from cellarkit import *


def build():
    lathe("tank", [(0.245, 0.0), (0.245, 0.030), (0.2455, 0.032), (0.256, 0.034), (0.2565, 0.036), (0.2565, 1.488), (0.255, 1.490)], "enamel-tan-tank", 72); lathe("ring", [(0.2565, 1.486), (0.2595, 1.489), (0.260, 1.505), (0.258, 1.512), (0.250, 1.514), (0, 1.518)], "enamel-gray-outdoor", 72); bits = []
    for x, y in ((-0.13, 0.02), (0.13, 0.05)): c = lathe("n", [(0.024, 1.514), (0.024, 1.522), (0.015, 1.526), (0.0145, 1.545), (0.017, 1.546), (0.017, 1.560), (0, 1.560)], "metal-copper-pipe", 18, role="dynamic"); c.location = (x, y, 0); bits.append(c)
    join("nipples", bits); box("plate", (-0.05, -0.2585, 0.30), (0.05, -0.250, 0.44), "enamel-tan-tank", 0.003)
    v = [lathe("v", [(0.013, 0), (0.013, 0.05), (0.018, 0.052), (0.018, 0.070), (0, 0.071)], "metal-brass", 16, role="dynamic")]; v[0].rotation_euler = (math.radians(90), 0, 0); v[0].location = (0, -0.186 - 0.0, 0.11)
