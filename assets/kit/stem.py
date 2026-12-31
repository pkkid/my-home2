"""The stand two desk lamps share: a thick round wood base with a small push button and a charging port, a black stem that bends over at the top, and a black
socket that hangs from it, tilted toward the viewer."""
import sys
from bl.common import *
from famkit import *

K = "metal-black-powder"


def stand(height, tilt, back=0.026):
    """Returns the parts, the rim of the socket, and the direction in which the bulb hangs. tilt: degrees from straight down toward -Y."""
    parts = []; R, h = 0.074, 0.030; ring = [(R * math.cos(a), R * math.sin(a)) for a in (2 * math.pi * k / 56 for k in range(56))]
    parts.append(slab("base", ring, 0.0015, h, "wood-tan-natural", edge=0.0030, steps=3, seed=4, angle=40)); parts.append(turned("felt", [(0, 0), (R - 0.006, 0), (R - 0.006, 0.002)], "rubber-black", segments=36))
    parts.append(place(turned("button", [(0.0072, 0), (0.0072, 0.0012), (0.0060, 0.0014), (0.0058, 0.0032), (0.0046, 0.0040), (0, 0.0042)], "metal-aluminum-satin", segments=20), (0.0, -0.046, h - 0.0002)))
    port = box("port", (-0.0085, -R - 0.0004, 0.0110), (0.0085, -R + 0.004, 0.0200), "plastic-black-matte", bevel=0.0008); slot = box("slot", (-0.0062, -R - 0.0007, 0.0135), (0.0062, -R + 0.002, 0.0175), "rubber-black", bevel=0); parts += [port, slot]
    d = Vector((0, -math.sin(math.radians(tilt)), -math.cos(math.radians(tilt)))); y = back; top = Vector((0, y - 0.045, height)); line = [(0, y, h - 0.001), (0, y, height * 0.45), (0, y, height * 0.78)] + [tuple(p) for p in smooth_line([(0, y, height * 0.80), (0, y - 0.001, height * 0.90), (0, y - 0.012, height * 0.975), (0, y - 0.030, height * 1.0), tuple(top + d * 0.004)], 14)]
    parts.append(rod("stem", line, 0.0052, K, segments=14)); parts.append(turned("flange", [(0.0125, h - 0.0004), (0.0125, h + 0.0016), (0.0112, h + 0.0024), (0.0058, h + 0.0030)], K, segments=24)); shift(parts[-1], (0, y, 0))
    s = turned("socket", [(0, 0.058), (0.0052, 0.058), (0.0056, 0.050), (0.0145, 0.047), (0.0185, 0.042), (0.0190, 0.039), (0.0190, 0.022), (0.0196, 0.0212), (0.0196, 0.0002), (0.0184, -0.0010), (0.0165, 0.0), (0.0150, 0.004), (0.0150, 0.012), (0, 0.012)], K, segments=28, angle=30); at = top + d * 0.050
    parts.append(place(s, at, -d)); parts.append(place(turned("ridge", [(0.0190, 0.026), (0.0201, 0.0265), (0.0201, 0.0285), (0.0190, 0.029)], K, segments=28), at, -d)); return parts, at, d


def cord(start, out=0.045, r=0.0024):
    """A short length of cord that leaves the base at the back and lies on the desk."""
    x, y = start; return rod("cord", smooth_line([(x, y - 0.008, 0.008), (x, y + 0.004, 0.0055), (x + 0.004, y + out * 0.45, r), (x + 0.012, y + out, r)], 10), r, "rubber-black", segments=6)


def middle():
    """Moves everything so that the asset's origin is under its middle."""
    obs = [o for o in bpy.data.objects if o.type == "MESH"]; P = [v.co for o in obs for v in o.data.vertices]; d = [-(min(p[i] for p in P) + max(p[i] for p in P)) / 2 for i in (0, 1)]
    for o in obs: o.data.transform(Matrix.Translation((d[0], d[1], 0)))
    print("path base stands at", [round(x, 3) for x in d])
