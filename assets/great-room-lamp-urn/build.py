"""Table lamp: a clear glass bowl between silver collars on a stepped silver foot, a white bell shade with ribs, and a clear ball on top."""
from bl.common import *
from lightkit import *
S, F = "metal-silver-satin", "fabric-shade-ivory"


def build():
    low = [(0, 0), (.0720, 0), (.0740, .003), (.0740, .010), (.0700, .014), (.0600, .018), (.0540, .026), (.0380, .034), (.0240, .046), (.0170, .062), (.0155, .080), (.0210, .088), (.0210, .095), (.0160, .101), (.0190, .112), (.0330, .122), (.0380, .128), (.0360, .133), (0, .134)]; a = turned("foot", low, S, segments=44, role="dynamic"); smooth(a, 34)
    glass = [(.0350, .1335), (.0520, .140), (.0760, .156), (.0920, .180), (.0970, .206), (.0900, .230), (.0700, .248), (.0440, .258), (.0330, .264)]; g = turned("urn", glass, "glass-clear", segments=48, role="glass"); smooth(g, 60)
    up = [(.0340, .2635), (.0370, .267), (.0370, .273), (.0300, .279), (.0180, .286), (.0130, .300), (.0120, .330), (.0160, .338), (.0160, .345), (.0110, .352), (.0100, .410), (.0140, .416), (.0140, .424), (.0060, .430), (0, .431)]; b = turned("neck", up, S, segments=36, role="dynamic"); smooth(b, 34); core = turned("core", [(.0060, .133), (.0060, .265)], S, segments=16, role="dynamic"); P = [a, b, core]
    zs = .515; P += socket((0, 0, zs), mat=S); P.append(turned("stem", [(.0045, .428), (.0045, zs - .040)], S, segments=12, role="dynamic")); bulb("bulb", (0, 0, zs + .002), size=.96); top = .7060; P += [harp(.480, top + .0004, width=.048, mat=S)] + spider(top, (.090, .090), mat=S, corners=False, dip=.004)
    line = curve([(.460, .1900), (.500, .1730), (.560, .1480), (.620, .1240), (.670, .1060), (.710, .0950)], 10); n = 64; ribs = 8
    def ring(z, r, e=0): return [((r * (1 - .035 * abs(math.sin(ribs / 2 * t)) ** 1.0) + e) * math.cos(t), (r * (1 - .035 * abs(math.sin(ribs / 2 * t))) + e) * math.sin(t), z - .006 * abs(math.sin(ribs / 2 * t)) * (z < .465)) for t in (2 * math.pi * k / n for k in range(n))]
    rows = [ring(z, r) for z, r in line]; shell("shade", rows, F, thick=.0012, wrap=True, angle=42); trim = [rod("rib", [Vector(r[k * n // ribs]) * 1.0 + Vector((r[k * n // ribs][0], r[k * n // ribs][1], 0)).normalized() * .0005 for r in rows], .0014, F, segments=5) for k in range(ribs)]
    for r in (rows[0], rows[-1]): trim.append(hoop("edge", [Vector(p) for p in r][::2], .0024, F))
    fuse("shade-trim", trim); P.append(turned("cap", [(.003, .704), (.004, .709), (.012, .711), (.012, .714), (.005, .718), (.006, .722), (0, .723)], S, segments=20, role="dynamic")); fuse("metal", P); k = turned("ball", [(.004, .7215), (.012, .725), (.0165, .734), (.0165, .742), (.012, .751), (0, .755)], "glass-clear", segments=20, role="glass"); smooth(k, 60)
