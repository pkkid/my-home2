"""A white home sewing machine with a pale blue front panel, a stitch dial, and a handwheel. No name on it."""
from famkit import *


W_, BLUE, GRAY = "enamel-appliance-white", "paint-sewing-blue", "plastic-silver-gray"


def plate(name, outline, y0, y1, mat, edge, steps=4, **kw):
    """A slab that stands upright: outline is (x, z), y0 the front, y1 the back."""
    o = slab(name, [(x, -z) for x, z in outline][::-1], y0, y1, mat, edge=edge, steps=steps, **kw); o.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))); world_uv(o)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method="BEAUTY", ngon_method="EAR_CLIP"); bm.to_mesh(o.data); bm.free(); harden(o, 35); return o


def build():
    parts = []; bed = plate("bed", rounded([(-0.190, 0.006), (0.186, 0.006), (0.186, 0.074), (-0.190, 0.074)], [0.008, 0.008, 0.009, 0.012], 3), -0.088, 0.070, W_, 0.007, 3); parts.append(bed)
    for x in (-0.165, 0.160):
        for y in (-0.065, 0.048): parts.append(turned("foot", [(0, 0), (0.010, 0), (0.011, 0.002), (0.010, 0.008), (0, 0.008)], "rubber-black", segments=12)); shift(parts[-1], (x, y, 0))
    body = [(0.088, 0.060), (0.186, 0.060), (0.186, 0.200), (0.180, 0.262), (0.156, 0.286), (-0.100, 0.290), (-0.165, 0.284), (-0.190, 0.258), (-0.194, 0.190), (-0.184, 0.158), (-0.108, 0.154), (-0.096, 0.190), (0.060, 0.196), (0.084, 0.176)]
    parts.append(plate("body", rounded(body, [0.017, 0.017, 0.03, 0.035, 0.035, 0.02, 0.03, 0.032, 0.02, 0.018, 0.020, 0.022, 0.030, 0.020], 5), -0.058, 0.060, W_, 0.016, 4))
    parts.append(plate("panel", rounded([(0.112, 0.082), (0.180, 0.082), (0.180, 0.200), (0.172, 0.256), (0.150, 0.271), (0.098, 0.271), (0.110, 0.190)], [0.008, 0.008, 0.02, 0.02, 0.02, 0.012, 0.03], 4), -0.0600, -0.050, BLUE, 0.0022, 2))
    dial = turned("dial", [(0, 0), (0.0255, 0), (0.0262, 0.0015), (0.0255, 0.0100), (0.0235, 0.0140), (0.0205, 0.0155), (0, 0.0160)], W_, segments=36, role="dynamic"); parts.append(place(dial, (0.146, -0.0595, 0.140), (0, -1, 0))); parts.append(turned("ring", [(0.0262, 0), (0.0325, 0), (0.0318, 0.0012), (0.0262, 0.0014)], GRAY, segments=36)); place(parts[-1], (0.146, -0.0595, 0.140), (0, -1, 0)); parts.append(box("mark", (0.1452, -0.0762, 0.149), (0.1468, -0.0752, 0.159), "plastic-graphite", bevel=0.0002, role="dynamic"))
    for x, r in ((0.128, 0.0085), (0.156, 0.0085)): k = turned("knob", [(0, 0), (r, 0), (r + 0.0004, 0.001), (r, 0.006), (r - 0.0014, 0.0075), (0, 0.0078)], W_, segments=20, role="dynamic"); parts.append(place(k, (x + 0.004, -0.0595, 0.226), (0, -1, 0)))
    wheel = turned("handwheel", [(0, 0), (0.0300, 0), (0.0318, 0.002), (0.0322, 0.004), (0.0322, 0.013), (0.0300, 0.0165), (0.0180, 0.0175), (0.0165, 0.0150), (0, 0.0148)], W_, segments=40, role="dynamic"); parts.append(place(wheel, (0.1835, 0.000, 0.214), (1, 0, 0)))
    parts.append(plate("lever", rounded([(0.020, 0.200), (0.046, 0.200), (0.044, 0.214), (0.022, 0.214)], 0.004, 2), -0.0640, -0.055, W_, 0.0012, 2)); parts.append(box("window", (-0.070, -0.0588, 0.222), (-0.026, -0.0572, 0.236), "plastic-graphite", bevel=0.0004))
    # the needle side: head cover seam, needle bar, presser foot, plate
    parts += [box("seam", (-0.1030, -0.0586, 0.160), (-0.1018, -0.0570, 0.288), GRAY, bevel=0), box("slot", (-0.1320, -0.0586, 0.196), (-0.1296, -0.0570, 0.262), "rubber-black", bevel=0), box("slot", (-0.0900, -0.0586, 0.200), (-0.0876, -0.0570, 0.262), "rubber-black", bevel=0), box("under", (-0.178, -0.040, 0.1535), (-0.116, 0.044, 0.1600), "plastic-graphite", bevel=0.001)]
    C = "metal-chrome-polished"; nx, ny = -0.146, -0.012; parts += [rod("needle-bar", [(nx, ny, 0.120), (nx, ny, 0.158)], 0.0032, C, segments=12, role="dynamic"), rod("needle", [(nx, ny, 0.088), (nx, ny, 0.121)], [0.0003, 0.0007], C, segments=6, role="dynamic"), box("clamp", (nx - 0.0055, ny - 0.0045, 0.118), (nx + 0.0055, ny + 0.0045, 0.126), C, bevel=0.0008, role="dynamic"), rod("clamp-screw", [(nx + 0.005, ny, 0.122), (nx + 0.014, ny, 0.122)], [0.0022, 0.0030], C, segments=10, role="dynamic")]
    parts += [rod("foot-bar", [(nx, ny + 0.013, 0.086), (nx, ny + 0.013, 0.158)], 0.0032, C, segments=12, role="dynamic"), box("foot-holder", (nx - 0.004, ny - 0.002, 0.084), (nx + 0.004, ny + 0.016, 0.098), C, bevel=0.001, role="dynamic")]
    for s in (-1, 1): parts.append(bar("toe", [(nx + s * 0.0055, ny + 0.012, 0.0790), (nx + s * 0.0055, ny - 0.008, 0.0780), (nx + s * 0.0060, ny - 0.018, 0.0815)], [0.0070, 0.0070, 0.0060], 0.0016, C, r=0.0005, corner=1, ease=0, role="dynamic"))
    parts.append(slab("needle-plate", rounded([(-0.186, -0.040), (-0.092, -0.040), (-0.092, 0.034), (-0.186, 0.034)], 0.006, 3), 0.0735, 0.0750, "steel-brushed", edge=0.0004, steps=1)); parts.append(slab("cover", rounded([(-0.180, -0.082), (-0.104, -0.082), (-0.104, -0.043), (-0.180, -0.043)], 0.006, 3), 0.0735, 0.0746, "plastic-clear-gray", edge=0.0004, steps=1))
    for k in range(3): parts.append(box("feed", (nx - 0.010 + k * 0.0075, ny - 0.012, 0.0748), (nx - 0.0065 + k * 0.0075, ny + 0.010, 0.0756), "steel-galvanized", bevel=0, role="dynamic"))
    parts.append(box("bed-seam", (0.058, -0.0884, 0.008), (0.0592, 0.0704, 0.0744), GRAY, bevel=0))
    # on top: thread on its pin, guides, bobbin winder
    parts += [rod("pin", [(0.030, 0.012, 0.286), (0.030, 0.012, 0.330 - 0.026)], 0.0022, W_, segments=8, role="dynamic")]
    spool = turned("spool", [(0, 0), (0.0125, 0), (0.0125, 0.0025), (0.0060, 0.0035)], "plastic-white", segments=20, role="dynamic"); shift(spool, (0.030, 0.012, 0.2885)); parts += [spool, shift(turned("thread", [(0.0060, 0.0035), (0.0105, 0.0045), (0.0110, 0.0060), (0.0108, 0.0225), (0.0100, 0.0240), (0.0050, 0.0245), (0.0048, 0.0262), (0.0110, 0.0265), (0.0112, 0.0285), (0, 0.0287)], PAINTED, segments=20, role="dynamic"), (0.030, 0.012, 0.2885))]; paint(parts[-1], "coral")
    guide = lambda x: rod("guide", [(x - 0.006, -0.010, 0.286), (x - 0.006, -0.010, 0.2935), (x + 0.006, -0.010, 0.2935), (x + 0.006, -0.010, 0.286)], 0.0010, C, segments=6, role="dynamic"); parts += [guide(-0.040), guide(-0.105)]
    parts += [turned("winder", [(0, 0.284), (0.0075, 0.284), (0.0075, 0.2935), (0.0030, 0.2945), (0.0028, 0.2990), (0, 0.2995)], W_, segments=16, role="dynamic")]; shift(parts[-1], (0.110, 0.010, 0)); parts.append(box("handle-gap", (-0.060, 0.018, 0.2880), (0.085, 0.040, 0.2905), GRAY, bevel=0.0008))
    fuse("sewing-machine", parts)
