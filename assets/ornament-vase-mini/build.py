"""Tiny bottle vase: blue-gray glaze over a bare stoneware foot."""
from bl.common import *
from leafkit import lathe_uv


def build():
    foot = lathe("foot", [(0, 0.001), (0.0115, 0.001), (0.0125, 0), (0.0150, 0), (0.0160, 0.0012), (0.0205, 0.0100), (0.0218, 0.0145)], "stoneware-light", segments=32, role="dynamic")
    body = lathe("glaze", [(0.0216, 0.0143), (0.0224, 0.0150), (0.0242, 0.0230), (0.0248, 0.0310), (0.0240, 0.0390), (0.0212, 0.0470), (0.0160, 0.0545), (0.0110, 0.0610), (0.0083, 0.0680), (0.0076, 0.0760), (0.0084, 0.0840), (0.0106, 0.0888), (0.0104, 0.0900), (0.0093, 0.0896), (0.0068, 0.0840), (0.0060, 0.0760), (0.0065, 0.0660), (0.0, 0.0600)], "glaze-blue-gray", segments=32, role="dynamic")
    lathe_uv(foot, 0.12); lathe_uv(body, 0.05); join("vase", [foot, body])
