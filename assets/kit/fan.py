"""The two ceiling fans of the kids' rooms: close to the ceiling, five blades with a round medal under each, a frosted bell bowl, two pull chains.
Origin: where the housing meets the ceiling. Everything that turns is one object, `spin`."""
from kidkit import *


def fan(metal, blade_mat, bowl_z, chain_z, span=1.07, turn=0.35):
    """bowl_z: how far the bowl hangs down, chain_z: where the chains end."""
    k = bowl_z / 0.37; Z = lambda z: -z * k; fixed = []; R = span / 2
    fixed.append(turned("housing", [(0.108, 0.0), (0.113, -0.002), (0.113, -0.012), (0.110, -0.016), (0.110, Z(0.022)), (0.115, Z(0.028)), (0.1175, Z(0.042)), (0.1175, Z(0.088)), (0.1150, Z(0.098)), (0.1100, Z(0.102)), (0.1085, Z(0.108)), (0.1030, Z(0.116)), (0.094, Z(0.121)), (0.080, Z(0.123)), (0.030, Z(0.123))], metal, 52, role="shell", angle=32))
    for i in range(22):                                      # air slots on the lower edge
        a = 2 * math.pi * i / 22; o = box("vent", (-0.0032, -0.0070, -0.0006), (0.0032, 0.0070, 0.0010), "rubber-black", 0.0006); place(o, (0.1062 * math.cos(a), 0.1062 * math.sin(a), Z(0.1122)), (math.cos(a) * 0.75, math.sin(a) * 0.75, -0.66)); m = o.matrix_basis.copy(); fixed.append(o)
    fixed.append(turned("switchbox", [(0.030, Z(0.146)), (0.052, Z(0.147)), (0.056, Z(0.151)), (0.056, Z(0.182)), (0.060, Z(0.186)), (0.072, Z(0.189)), (0.078, Z(0.194)), (0.078, Z(0.203)), (0.070, Z(0.206)), (0.012, Z(0.207)), (0.0045, Z(0.210)), (0.0045, Z(0.362))], metal, 40, role="shell", angle=32))
    out = [(0.1360, 0.2070), (0.1385, 0.2100), (0.1360, 0.2140), (0.1290, 0.2190), (0.1265, 0.2260), (0.1290, 0.2360), (0.1300, 0.2480), (0.1255, 0.2650), (0.1130, 0.2850), (0.0940, 0.3040), (0.0760, 0.3200), (0.0580, 0.3350), (0.0400, 0.3460), (0.0220, 0.3520), (0.0060, 0.3535)]
    inn = [(max(r - 0.0038, 0.0055), z - 0.0026 * min(1, i / 3)) for i, (r, z) in enumerate(out)]; ring = [(r, Z(z)) for r, z in out] + [(r, Z(z)) for r, z in inn[::-2]] + [(out[0][0], Z(out[0][1]))]; fixed.append(turned("bowl", ring, "glass-frosted-white", 50, role="shell", angle=70))
    fixed.append(turned("cap", [(0.0050, Z(0.350)), (0.0220, Z(0.3515)), (0.0235, Z(0.3540)), (0.0205, Z(0.3575)), (0.0130, Z(0.3615)), (0.0080, Z(0.3650)), (0.0070, Z(0.3685)), (0.0040, Z(0.3700)), (0, Z(0.3702))], metal, 24, angle=45))
    for s in (-1, 1):                                        # pull chains: small balls on a line, with a bell at the end
        x, y = s * 0.0125, 0.006 * s; end = -chain_z + (0.022 if s > 0 else 0.0); z = Z(0.3600); n = int((z - end - 0.022) / 0.0056)
        for i in range(n): b = lathe("ball", [(0, -0.0016), (0.0014, -0.0008), (0.0014, 0.0008), (0, 0.0016)], "metal-nickel", segments=5, role="dynamic"); b.data.transform(Matrix.Translation((x, y, z - 0.0056 * i))); fixed.append(b)
        fixed.append(rod("cord", [(x, y, z), (x, y, end + 0.02)], 0.0004, "metal-nickel", 3)); fixed.append(turned("bell", [(0, end + 0.023), (0.0022, end + 0.022), (0.0028, end + 0.016), (0.0050, end + 0.006), (0.0052, end + 0.001), (0.0040, end), (0, end)], metal, 12)); fixed[-1].data.transform(Matrix.Translation((x, y, 0)))
    for s in (-1, 1): at = Vector((s * 0.030, 0, Z(0.222))); d = Vector((s * 0.55, 0, -1)); bulb(f"bulb-{1 if s < 0 else 2}", at, d, size=0.72, segments=12); sk = lathe("socket", [(0, -0.020), (0.012, -0.020), (0.0135, -0.016), (0.0135, 0), (0.0110, 0.001)], "plastic-white", segments=14, role="dynamic"); fixed.append(place(sk, at, d))
    fuse("fan-fixed", fixed); parts = [turned("hub", [(0.028, Z(0.1235)), (0.088, Z(0.1240)), (0.091, Z(0.127)), (0.091, Z(0.138)), (0.087, Z(0.1425)), (0.060, Z(0.1455)), (0.028, Z(0.1460))], metal, 48, angle=32)]; za = Z(0.136); T = 0.0060; su, sv = material_spec(blade_mat).get("size_m", [1, 1])
    for i in range(5):
        tilt = Matrix.Rotation(2 * math.pi * i / 5 + turn, 4, "Z") @ Matrix.Translation((0, 0, za)) @ Matrix.Rotation(math.radians(-12), 4, "X"); r0 = 0.150; w0, w1 = 0.053, 0.064
        half = [(r0, 0.026), (r0 + 0.006, 0.040), (r0 + 0.020, 0.0490), (r0 + 0.045, w0)] + [(r0 + 0.045 + (R - 0.052 - r0 - 0.045) * t / 4, w0 + (w1 - w0) * t / 4) for t in range(1, 5)] + [(R - 0.052 + 0.052 * math.sin(math.radians(a)), w1 - 0.040 * (1 - math.cos(math.radians(a)))) for a in (12, 24, 36, 48, 60, 72, 84)]; poly = [(x, -y) for x, y in half] + [(x, y) for x, y in half[::-1]]
        b = extrude("blade", poly, T, blade_mat, "z", 0.0, 0.0011, role="dynamic", segments=1); b.data.transform(tilt); parts.append(b)
        arm = [(0.078, 0, 0.004), (0.098, 0, 0.001), (0.120, 0, -0.0075), (0.142, 0, -0.0085), (0.162, 0, -0.0055)]; a = bar("arm", arm, [0.044, 0.036, 0.030, 0.032, 0.040], [0.010, 0.009, 0.008, 0.007, 0.005], metal, across=(0, 1, 0), r=0.003, corner=2, role="dynamic"); a.data.transform(tilt); parts.append(a)
        m = turned("medal", [(0, 0.0095), (0.011, 0.0092), (0.0150, 0.0080), (0.0170, 0.0060), (0.0195, 0.0056), (0.0215, 0.0072), (0.0250, 0.0088), (0.0290, 0.0080), (0.0315, 0.0050), (0.0320, 0.0)], metal, 22); m.data.transform(tilt @ Matrix.Translation((0.200, 0, 0.0)) @ Matrix.Diagonal((1.35, 0.95, -1, 1))); m.data.flip_normals(); parts.append(m)
        for x, y in ((0.182, 0.020), (0.182, -0.020), (0.226, 0.0)):
            for q in screw((x, y, T), (0, 0, 1), 0.0042, "metal-nickel" if metal != "enamel-white-warm" else metal): q.data.transform(tilt @ q.matrix_basis); q.matrix_basis = Matrix.Identity(4); parts.append(q)
    fuse("spin", parts)
