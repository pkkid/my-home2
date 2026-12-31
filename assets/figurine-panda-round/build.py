"""A round glazed panda, a small bank. An own design."""
from kidkit import *


from plush import *


def build():
    w, k = "ceramic-white-satin", "glaze-panda-black"; b = turned("body", [(0, 0), (0.020, 0), (0.0235, 0.0008)] + [(0.0412 * math.cos(a) ** 0.92, 0.0385 + (0.0405 if a > 0 else 0.0375) * math.sin(a)) for a in np.linspace(-0.88, 1.52, 24)] + [(0, 0.0790)], w, 44, role="dynamic"); smooth(b, 60); b.data.transform(Matrix.Diagonal((1, 0.95, 1, 1))); parts = []
    for s in (-1, 1): h, n = on(b, (s * 0.0142, -0.0370, 0.0535), (s * 0.28, -1, 0.15)); parts += [ball("ear", (s * 0.0245, 0.002, 0.0750), (0.0100, 0.0058, 0.0098), k, (0, s * 20, 0)), patch("eye", b, (s * 0.0150, -0.04, 0.0500), (s * 0.28, -1, 0.15), 0.0072, 0.0092, k, 0.0004, spin=s * -0.6, rings=4, sides=22), bead(h + n * 0.0004, n, 0.0021, "plastic-white", 0.3), ball("foot", (s * 0.0170, -0.0315, 0.0068), (0.0105, 0.0110, 0.0068), k, (12, 0, s * 12)), ball("arm", (s * 0.0375, -0.0110, 0.0320), (0.0060, 0.0095, 0.0140), k, (24, s * -14, 0))]
    h, n = on(b, (0, 0, 0.0415), (0, -1, 0)); parts.append(ball("nose", h, (0.0040, 0.0020, 0.0026), k)); parts.append(patch("slot", b, (0, 0.006, 0.08), (0, 0, 1), 0.0088, 0.0011, "rubber-black", 0.0002, rings=2, sides=20)); fuse("details", parts); ground(None)
