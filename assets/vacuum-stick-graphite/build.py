"""A cordless stick vacuum of our own design, standing upright as on its charging stand. The floor head and everything above its joint are two objects, because the joint bends while somebody vacuums."""
from garagekit import *

GRA, BLK, SMK, SIL, ORA, RUB = "plastic-graphite", "plastic-black-satin", "plastic-smoke-dark", "metal-silver-satin", "plastic-orange", "rubber-black"
NECK = V((0, 0.030, 0.058)); D = dict(role="dynamic")


def oval(w, d, z, y=0.0, e=0.8, n=28, x=0.0):
    return [V((x + w * math.copysign(abs(math.cos(t)) ** e, math.cos(t)), y + d * math.copysign(abs(math.sin(t)) ** e, math.sin(t)), z)) for t in (2 * math.pi * k / n for k in range(n))]


def head():
    p = []; side = soften([(-0.078, 0.006), (-0.080, 0.026), (-0.066, 0.046), (-0.030, 0.053), (0.018, 0.044), (0.034, 0.022), (0.034, 0.006)], 0.010, 4)      # y and z, seen from the side
    p.append(plate(side, 0.236, GRA, 0.004, "yz", -0.118, segments=3, **D))
    for s in (-1, 1): p.append(plate(soften([(-0.081, 0.004), (-0.083, 0.027), (-0.068, 0.049), (-0.029, 0.056), (0.020, 0.047), (0.037, 0.023), (0.037, 0.004)], 0.010, 4), 0.010, BLK, 0.003, "yz", 0.115 if s > 0 else -0.125, segments=3, **D))
    p.append(plate(soften([(-0.0815, 0.010), (-0.0830, 0.027), (-0.0700, 0.0465), (-0.0400, 0.0540), (-0.0380, 0.0520), (-0.0660, 0.0440), (-0.0780, 0.0255), (-0.0770, 0.010)], 0.002, 2), 0.212, SMK, 0.0008, "yz", -0.106, **D))      # the window over the brush
    p.append(rod((-0.108, -0.055, 0.0215), (0.108, -0.055, 0.0215), 0.0205, "velvet-black", 20, **D)); p.append(box("strip", (-0.112, -0.030, 0.0025), (0.112, -0.022, 0.012), RUB, bevel=0.002, **D))
    for s in (-1, 1): p.append(turned(soften([(0, -0.007), (0.012, -0.007), (0.0135, -0.004), (0.0135, 0.004), (0.012, 0.007), (0, 0.007)], 0.002, 2, closed=False), (s * 0.082, 0.022, 0.0135), (1, 0, 0), RUB, 18, **D))
    p.append(loft([oval(0.034, 0.015, 0.036, 0.018), oval(0.030, 0.015, 0.046, 0.026), oval(0.022, 0.014, 0.053, 0.030)], BLK, 50, **D)); p.append(rod((-0.026, *NECK.yz), (0.026, *NECK.yz), 0.0135, SIL, 20, **D)); fuse("vacuum-head", p, "dynamic")


def body():
    p = []; Y = NECK.y
    # the wand, with a collar at each end
    p.append(loft([oval(0.0155, 0.0120, NECK.z - 0.004, Y), oval(0.0170, 0.0150, NECK.z + 0.018, Y), oval(0.0205, 0.0205, NECK.z + 0.034, Y, 1), oval(0.0205, 0.0205, NECK.z + 0.100, Y, 1), oval(0.0180, 0.0180, NECK.z + 0.106, Y, 1)], BLK, 50, **D))
    p.append(loft([oval(0.0165, 0.0185, z, Y, 0.95) for z in (0.150, 0.740)], GRA, 50, **D)); p.append(loft([oval(0.0168, 0.0188, z, Y, 0.95) for z in (0.168, 0.174)], SIL, 50, **D))
    p.append(loft([oval(a, b, z, Y, 0.9) for a, b, z in ((0.0185, 0.0205, 0.700), (0.0215, 0.0235, 0.706), (0.0215, 0.0235, 0.780), (0.0235, 0.0270, 0.800), (0.0260, 0.0300, 0.838), (0.0260, 0.0300, 0.880))], BLK, 50, **D)); p.append(box("latch", (-0.009, Y - 0.0285, 0.735), (0.009, Y - 0.018, 0.768), GRA, bevel=0.003, **D))
    # the dust bin lies across, dark and see-through, with a bright ring where it meets the motor
    c = 0.922; a = V((0, 0, 1)); prof = lambda pts: soften(pts, 0.006, 4, closed=False)
    p.append(turned(prof([(0, 0), (0.044, 0), (0.0520, 0.010), (0.0535, 0.024), (0.0535, 0.112)]), (0, -0.112 + 0.0, c), (0, 1, 0), SMK, 40, **D))
    p.append(turned([(0.0530, 0), (0.0555, 0.001), (0.0555, 0.010), (0.0530, 0.011)], (0, -0.004, c), (0, 1, 0), SIL, 40, **D))
    p.append(turned(prof([(0.0520, 0), (0.0560, 0.004), (0.0560, 0.062), (0.0500, 0.086), (0.0340, 0.096), (0, 0.096)]), (0, 0.006, c), (0, 1, 0), BLK, 40, **D))
    for k in range(18): t = 2 * math.pi * k / 18; p.append(box("vent", (math.cos(t) * 0.041 - 0.0022, 0.0925, c + math.sin(t) * 0.041 - 0.0022), (math.cos(t) * 0.041 + 0.0022, 0.0975, c + math.sin(t) * 0.041 + 0.0022), SIL, bevel=0.0006, **D))
    p.append(turned([(0.030, 0), (0.0325, 0.001), (0.0325, 0.004), (0.030, 0.005)], (0, -0.1155, c), (0, 1, 0), BLK, 32, **D))
    # motor case on top of it, the loop of the handle, and the battery below at the back
    case = soften([(-0.060, 0.955), (-0.050, 0.985), (0.020, 1.000), (0.100, 1.004), (0.112, 0.985), (0.112, 0.900), (0.100, 0.880), (0.060, 0.880), (0.040, 0.940)], 0.012, 4); p.append(plate(case, 0.070, GRA, 0.012, "yz", -0.035, segments=4, **D))
    loop = soften([(-0.060, 0.970), (-0.052, 1.030), (-0.020, 1.075), (0.070, 1.098), (0.112, 1.092), (0.118, 0.970)], 0.028, 7); hole = soften([(-0.026, 0.992), (-0.022, 1.024), (0.002, 1.046), (0.066, 1.062), (0.084, 1.054), (0.086, 1.000)], 0.014, 5)
    p.append(plate(loop, 0.034, GRA, 0.0095, "yz", -0.017, segments=4, holes=[hole], **D)); p.append(pipe([(0, 0.000, 1.0605), (0, 0.070, 1.0785)], 0.0185, RUB, bend=0, segments=20, **D)); p.append(plate(soften([(-0.004, 1.046), (0.020, 1.053), (0.018, 1.040), (0.002, 1.034)], 0.003, 3), 0.012, BLK, 0.002, "yz", -0.006, **D))
    p.append(plate(soften([(0.078, 1.082), (0.108, 1.0945), (0.1215, 1.086), (0.1195, 1.040), (0.1135, 1.040), (0.1125, 1.078), (0.104, 1.086)], 0.004, 3), 0.026, ORA, 0.002, "yz", -0.013, **D))
    p.append(plate(rrect(0.052, 0.782, 0.116, 0.894, 0.010, 4), 0.066, BLK, 0.008, "yz", -0.033, segments=3, **D)); p.append(plate(rrect(-0.019, 0.965, 0.019, 0.985, 0.003, 3), 0.002, BLK, 0.0008, "xz", 0.1115, **D))
    for k in range(3): p.append(box("led", (-0.010 + k * 0.008, 0.1130, 0.973), (-0.006 + k * 0.008, 0.1140, 0.977), "plastic-white", bevel=0, **D))
    o = fuse("vacuum-body", p, "dynamic"); hinge_at(o, NECK)


def build(): head(); body()
