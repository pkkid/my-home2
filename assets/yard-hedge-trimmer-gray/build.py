"""A cordless hedge trimmer that hangs by its rear handle, blade down in a sheath. z = 0 is the top of the prongs, the wall is y = 0."""
from garagekit import *

GRA, DARK, BLK, GRN, RUB, SIL = "plastic-gray-tool", "plastic-graphite", "plastic-black-satin", "plastic-green-tool", "rubber-black", "metal-silver-satin"
D = dict(role="dynamic")


def build():
    Y = -0.058; p = []
    # rear handle: a closed gray loop with a green soft grip on its inner side
    L = [(-0.018, Y, 0.0135), (0.040, Y, 0.0135), (0.058, Y, -0.040), (0.048, Y, -0.170), (-0.052, Y, -0.170), (-0.062, Y, -0.060)]; p.append(pipe(L, 0.0150, GRA, bend=0.034, segments=16, steps=6, closed=True, squash=(1.12, 0.95), **D)); p.append(pipe([(-0.0535, Y, -0.040), (-0.0545, Y, -0.044), (-0.0585, Y, -0.066), (-0.0590, Y, -0.085), (-0.0560, Y, -0.125), (-0.0535, Y, -0.152), (-0.0532, Y, -0.156)], [0.0148, 0.0162, 0.0170, 0.0172, 0.0168, 0.0162, 0.0148], GRN, bend=0, segments=16, squash=(1.12, 0.95), **D)); p.append(plate(soften([(-0.046, -0.070), (-0.033, -0.078), (-0.034, -0.104), (-0.040, -0.128), (-0.046, -0.132)], 0.005, 3), 0.014, BLK, 0.003, "xz", Y - 0.007, **D))
    # body with battery, vents, and gear cover
    p.append(plate(soften([(-0.066, -0.160), (0.056, -0.158), (0.070, -0.205), (0.066, -0.300), (0.044, -0.352), (-0.040, -0.352), (-0.070, -0.300), (-0.078, -0.215)], 0.022, 5), 0.094, GRA, 0.017, "xz", Y - 0.047, segments=4, **D))
    p.append(plate(soften([(0.030, -0.176), (0.080, -0.176), (0.090, -0.200), (0.088, -0.282), (0.076, -0.300), (0.030, -0.300)], 0.009, 4), 0.080, BLK, 0.008, "xz", Y - 0.040, segments=3, **D)); p.append(box("latch", (0.0800, Y - 0.016, -0.196), (0.0915, Y + 0.016, -0.182), GRN, bevel=0.003, **D))
    p.append(plate(soften([(-0.058, -0.196), (0.020, -0.186), (0.018, -0.236), (-0.050, -0.250)], 0.008, 4), 0.0045, DARK, 0.0016, "xz", Y - 0.0492, **D))
    for k in range(5): p.append(plate(soften([(-0.040 + k * 0.0115, -0.202 + k * 0.0012), (-0.0350 + k * 0.0115, -0.2015 + k * 0.0012), (-0.0380 + k * 0.0115, -0.236 + k * 0.0018), (-0.0430 + k * 0.0115, -0.2365 + k * 0.0018)], 0.002, 2), 0.003, "backing-black", 0.0004, "xz", Y - 0.0500, **D))
    p += [screw((x, Y - 0.0468, z), (0, -1, 0), 0.0034, SIL, 10) for x, z in ((-0.056, -0.180), (0.046, -0.330), (-0.048, -0.322), (0.022, -0.262))]
    p.append(plate(soften([(-0.034, -0.330), (0.036, -0.330), (0.044, -0.392), (0.028, -0.412), (-0.028, -0.412), (-0.044, -0.392)], 0.010, 4), 0.070, DARK, 0.010, "xz", Y - 0.035, segments=3, **D))
    # front handle: a black bow square to the body, and the clear shield
    zf = -0.318; p.append(pipe([(-0.030, Y - 0.044, zf + 0.010), (-0.066, Y - 0.064, zf - 0.004), (-0.112, Y - 0.052, zf - 0.020), (-0.112, Y + 0.044, zf - 0.020), (-0.066, Y + 0.050, zf - 0.004), (-0.030, Y + 0.042, zf + 0.010)], 0.0115, BLK, bend=0.028, segments=14, steps=5, **D)); p.append(pipe([(-0.112, Y - 0.030, zf - 0.020), (-0.112, Y + 0.024, zf - 0.020)], 0.0135, RUB, bend=0, segments=14, **D))
    p.append(plate(soften([(-0.120, Y - 0.052), (0.066, Y - 0.052), (0.066, Y + 0.050), (-0.120, Y + 0.050)], 0.018, 4), 0.0045, BLK, 0.0014, "xy", -0.402, **D))
    # blade guard over a double-sided bar: long sheath with ribs, the steel end of the bar shows above it
    p.append(box("bar", (-0.0150, Y - 0.0040, -0.450), (0.0150, Y + 0.0040, -0.400), SIL, bevel=0.0006, **D))
    for s in (-1, 1): p.append(plate(soften([(s * 0.014, -0.422), (s * 0.034, -0.428), (s * 0.034, -0.436), (s * 0.014, -0.444)][::s], 0.0015, 2), 0.0030, "steel-brushed", 0.0004, "xz", Y - 0.0030, **D))
    p.append(plate(soften([(-0.041, -0.440), (0.041, -0.440), (0.039, -0.990), (0.026, -1.016), (-0.026, -1.016), (-0.039, -0.990)], 0.008, 4), 0.022, BLK, 0.0040, "xz", Y - 0.011, segments=3, **D))
    for s in (-1, 1): p.append(plate(soften([(s * 0.026, -0.460), (s * 0.031, -0.460), (s * 0.030, -0.975), (s * 0.025, -0.975)][::s], 0.0015, 2), 0.0040, BLK, 0.0010, "xz", Y - 0.0128, **D))
    p.append(plate(rrect(-0.009, -0.992, 0.009, -0.980, 0.0055, 4), 0.0225, "backing-black", 0.0003, "xz", Y - 0.01125, **D)); fuse("hedge-trimmer", p, "dynamic")
