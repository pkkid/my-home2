"""White ceramic jar with fourteen colored pencils."""
from famkit import *


def build():
    jar = turned("jar", [(0, 0.0), (0.0340, 0.0), (0.0368, 0.0012), (0.0380, 0.0040), (0.0380, 0.0900), (0.0388, 0.0925), (0.0388, 0.0960), (0.0378, 0.0972), (0.0362, 0.0965), (0.0352, 0.0940), (0.0350, 0.0060), (0.0330, 0.0045), (0, 0.0045)], "ceramic-white", segments=40, role="dynamic"); smooth(jar, 40); rnd = random.Random(12); out = []
    colors = ["red", "yellow", "blue", "green", "orange", "purple", "azure", "pink", "brown", "lime", "teal", "coral", "navy", "gold"]
    for i, c in enumerate(colors):                             # points up, blunt ends on the bottom, each leaning on the rim
        a = 2 * math.pi * i / 14 * 1.0 + rnd.uniform(-0.1, 0.1); out_r = 0.0305 if i % 3 else 0.016; b = a + math.pi + rnd.uniform(-0.7, 0.7); foot = Vector((0.022 * math.cos(b), 0.022 * math.sin(b), 0.0085)) if i % 3 else Vector((0.006 * math.cos(b), 0.006 * math.sin(b), 0.0082)); rim = Vector((out_r * math.cos(a), out_r * math.sin(a), 0.096)); d = (rim - foot).normalized(); L = rnd.uniform(0.150, 0.176); out += pencil(foot + d * L, foot, c)
    join("pencils", out)
