"""Built-in beverage fridge, 15 inches: glass door in a mitered steel frame, straight tube handle, black inside with two wire shelves, a slotted grille below."""
from appliance import *


def build():
    B = "plastic-black-satin"; F, W = -0.294, 0.186; back = -0.2505; case = -0.2445
    # Case and liner are one shell with the opening in front.
    out = lambda y, d=0: (-W + d, W - d, 0.128 + d, 0.860 - d, 0.004, y); inn = lambda y, d=0: (-0.156 + d, 0.156 - d, 0.158 + d, 0.822 - d, 0.012, y)
    shell = loft("case", [out(0.295), out(case + 0.002), out(case, 0.002), inn(case), inn(case + 0.003, 0.0015), inn(0.200, 0.004)], ["metal-black-powder", B], mats=[0, 0, 0, 1, 1, 0, 1], caps=(True, True))
    parts = [shell]
    for s in (-1, 1):
        for z in (0.335, 0.470, 0.605): parts.append(solid("ledge", s * 0.1545, s * 0.146, z - 0.013, z - 0.007, -0.222, 0.19, B, r=0.002, e=0.001, k=1))
        for z in (0.20, 0.26, 0.40, 0.54, 0.68, 0.74): parts.append(solid("rib", s * 0.1545, s * 0.1515, z, z + 0.012, -0.215, 0.19, B, r=0.001, e=0.0008, k=1))
    parts.append(solid("fan", -0.095, 0.095, 0.655, 0.790, 0.199, 0.186, B, r=0.01, e=0.003))
    for i in range(7): parts.append(solid("slot", -0.07, 0.07, 0.674 + i * 0.0145, 0.679 + i * 0.0145, 0.1845, 0.1862, "rubber-black", r=0.002, e=0.0004, k=1))
    parts.append(solid("floor", -0.150, 0.150, 0.1585, 0.170, -0.205, 0.19, B, r=0.003, e=0.002))
    parts.append(solid("control", -0.062, 0.062, 0.788, 0.8225, -0.232, -0.13, B, r=0.004, e=0.002))
    for x in (-0.045, 0.045): parts.append(turn("button", [(0, 0.0014), (0.0042, 0.0014), (0.005, 0.0006), (0.005, 0)], "plastic-silver-gray", (x, -0.232, 0.805), "-y", 14))
    # Grille and feet
    parts.append(solid("base", -W, W, 0.012, 0.1285, -0.205, 0.295, "metal-black-powder", r=0.002, e=0.001, ends=(True, False)))
    grille = [solid("grille", -0.183, 0.183, 0.066, 0.124, -0.262, -0.236, STEEL, r=0.003, e=0.0015)]
    for r in range(3):
        for i in range(9): x = -0.156 + i * 0.039; grille.append(solid("slot", x - 0.0155, x + 0.0155, 0.0795 + r * 0.0135, 0.0855 + r * 0.0135, -0.2632, -0.2615, "rubber-black", r=0.003, e=0.0004, k=2))
    parts.append(solid("kick", -0.178, 0.178, 0.012, 0.0665, -0.225, -0.205, "plastic-black-matte", r=0.002, e=0.001))
    for x in (-0.15, 0.15): parts += [turn("foot", [(0.018, 0), (0.019, 0.002), (0.019, 0.006), (0.006, 0.0075), (0.006, 0.014), (0, 0.014)], "rubber-black", (x, y, 0), segments=14) for y in (-0.17, 0.25)]
    parts += [solid("hinge", 0.150, 0.184, 0.8565, 0.8595, -0.283, -0.215, "metal-nickel", r=0.002, e=0.0008, plane="xz")]
    for i in range(3): parts.append(turn("screw", [(0, 0.0012), (0.0028, 0.0010), (0.0036, 0)], "metal-nickel", (0.160 + 0.008 * (i % 2), -0.236 + i * 0.008, 0.8593), segments=8))
    together("case", parts); together("grille", grille)
    wires = []
    for z in (0.605, 0.335):
        wires += rack(-0.146, 0.146, -0.214, 0.180, z, "plastic-silver-gray", bars=13, r=0.0015, frame=0.0024); wires.append(solid("trim", -0.149, 0.149, z - 0.014, z + 0.0035, -0.2205, -0.2160, "plastic-silver-gray", r=0.002, e=0.0012, k=2))
    together("shelves", wires, "dynamic")
    # Light and temperature display
    l = solid("light", -0.045, 0.045, -0.118, -0.100, 0.8222, 0.8185, "bulb-warm", r=0.004, e=0.001, plane="xy", role="light"); l["lamp"] = "inside"
    display([(-0.019, -0.2325, 0.797), (0.019, -0.2325, 0.797), (0.019, -0.2325, 0.814), (-0.019, -0.2325, 0.814)], "temperature")
    # The door
    x0, x1, z0, z1 = -0.177, 0.183, 0.131, 0.8545; hinge = (0.174, -0.262, 0.49); w = 0.040
    d = miter("frame", x0, x1, z0, z1, w, F, F + 0.012); i0, i1, k0, k1 = x0 + w, x1 - w, z0 + w, z1 - w
    R = lambda a, y, r=0.003: (x0 + a, x1 - a, z0 + a, z1 - a, r, y)
    d.append(loft("inner", [R(0.0008, F + 0.0118), R(0.0008, back - 0.001), R(0.002, back), R(0.030, back), R(0.034, back - 0.004), R(w - 0.0005, back - 0.004), R(w - 0.0005, F + 0.0035)], B, caps=(False, False)))
    d.append(loft("seal", [R(0.008, back + 0.0003, 0.006), R(0.009, back + 0.0045, 0.006), R(0.013, back + 0.006, 0.006), R(0.018, back + 0.0045, 0.006), R(0.019, back + 0.0003, 0.006)], "rubber-black", caps=(False, False), hard=False, angle=80))
    hx, hy = -0.144, F - 0.036; d.append(tube("handle", [Vector((hx, hy, 0.213)), Vector((hx, hy, 0.465)), Vector((hx, hy, 0.717))], [0.0074] * 3, STEEL_V, segments=20)); world_uv(d[-1])
    for z in (0.262, 0.668): d.append(turn("post", [(0.0062, -0.0005), (0.0062, 0.030)], STEEL_V, (hx, F, z), "-y", 16)); d.append(turn("cap", [(0.0092, 0), (0.0092, 0.002), (0.0062, 0.0028)], "metal-nickel", (hx, F, z), "-y", 16))
    pivot(together("door", d), hinge)
    pivot(together("door-glass", [pane(i0 - 0.0015, i1 + 0.0015, k0 - 0.0015, k1 + 0.0015, y) for y in (F + 0.0035, back - 0.006)]), hinge, "glass")
