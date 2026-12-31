#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""A treated pine pole: warm brown, with long drying cracks. Grain along u.

    materials/utility-pole-brown/make.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *
W, H, K = 2048, 1024, 1024; s = (H, W); grain = cloud(s, K, 3, 0.03, 0.0012, 0.7, 40); band = cloud(s, K, 4, 0.12, 0.01, 1.0, 14); big = cloud(s, K, 5, 0.9, 0.1, 1.2, 3); split = cloud(s, K, 6, 0.05, 0.0014, 1.1, 90); crack = step(1.9, 2.5, split)
c = ramp(0.55 * grain + 0.5 * band + 0.4 * big, [(-2.2, "#4e3526"), (-0.7, "#684833"), (0.7, "#7f5b42"), (2.2, "#957058")], True); c = mix(c, rgb("#2b1f18"), 0.8 * crack)
save("utility-pole-brown", c, relief(0.0003 * grain - 0.004 * crack, K, 0.8), 0.82 + 0.04 * grain, (2.0, 1.0), "Treated pine pole, warm brown with long drying cracks, grain along u", texels=K)
