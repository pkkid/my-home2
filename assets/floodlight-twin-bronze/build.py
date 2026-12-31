"""Floodlight with two bare reflector bulbs on a round plate. Each head turns on its own knuckle. The back of the plate is at y=0, the origin in its middle."""
from bl.common import *
from porchkit import *

BRONZE = "metal-bronze-dark"


def build():
    p = [place(turned("plate", [(0.0580, 0.0), (0.0600, 0.0015), (0.0600, 0.0110), (0.0575, 0.0160), (0.0500, 0.0190), (0.0160, 0.0220), (0.0140, 0.0240), (0, 0.0245)], BRONZE, 48), (0, 0, 0), (0, -1, 0))]; lit, shells = [], []; p += screw((0, -0.0244, 0), (0, -1, 0), 0.0050, BRONZE, role="shell")
    for s in (-1, 1):
        a = Vector((s * 0.030, -0.019, -0.004)); k = Vector((s * 0.052, -0.050, -0.010)); d = Vector((s * 0.42, -0.62, -0.60)).normalized()
        p.append(place(turned("boss", [(0.0135, -0.004), (0.0135, 0.006), (0.0115, 0.009), (0.0085, 0.010), (0.0085, 0.030)], BRONZE, 24), a, k - a)); p.append(place(turned("lock nut", [(0.0125, 0.012), (0.0135, 0.013), (0.0135, 0.019), (0.0125, 0.020), (0.0085, 0.020)], BRONZE, 6), a, k - a)); ax = d.cross(Vector((0, 0, 1))).normalized()
        p.append(place(turned("knuckle", [(0, -0.0115), (0.0125, -0.0115), (0.0135, -0.0100), (0.0135, -0.0015), (0.0127, -0.0006), (0.0127, 0.0006), (0.0135, 0.0015), (0.0135, 0.0100), (0.0125, 0.0115), (0, 0.0115)], BRONZE, 28), k, ax)); p += screw(k + ax * 0.0114, ax, 0.0052, BRONZE, role="shell")
        head = [turned("neck", [(0.0085, 0.008), (0.0100, 0.014), (0.0205, 0.020), (0.0235, 0.025), (0.0245, 0.062), (0.0255, 0.066), (0.0255, 0.072), (0.0235, 0.073), (0.0200, 0.060)], BRONZE, 32)]; cone = turned("cone", [(0.0190, 0.064), (0.0200, 0.074), (0.0260, 0.083), (0.0400, 0.106), (0.0520, 0.126), (0.0560, 0.134), (0.0575, 0.1400), (0.0575, 0.1445), (0.0562, 0.1462), (0.0546, 0.1455), (0.0544, 0.1430)], "metal-aluminum-satin", 40)
        front = lathe("front", [(0.0546, 0.1436), (0.0520, 0.1455), (0.0440, 0.1482), (0.0300, 0.1505), (0.0150, 0.1518), (0, 0.1522)], "bulb-warm", segments=40, role="light"); smooth(front, 60)
        for o in head + [cone, front]: place(o, k, d)
        p += head; shells.append(cone); lit.append(front)
    fuse("fixture", p + shells); fuse("bulbs", lit)["role"] = "light"
