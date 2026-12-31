"""Writes Blender's own AgX view transform as a 3D table for the browser: build/pack/agx.lut"""
import pathlib, struct, sys
import bpy, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from bl.common import ROOT, reset

N, LO, HI = 64, -12.5, 6.0
s = reset(); s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.display_settings.display_device = "sRGB"
axis = 2.0 ** np.linspace(LO, HI, N, dtype=np.float32)
b, g, r = np.meshgrid(axis, axis, axis, indexing="ij")
px = np.stack([r, g, b, np.ones_like(r)], -1).reshape(N, N * N, 4)
img = bpy.data.images.new("lut", N * N, N, float_buffer=True, alpha=True); img.colorspace_settings.name = "Linear Rec.709"
img.pixels.foreach_set(px.ravel().astype(np.float32))
s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_depth = "16"; s.render.image_settings.color_mode = "RGBA"
tmp = ROOT / "build/lut.png"; img.save_render(str(tmp), scene=s)
back = bpy.data.images.load(str(tmp)); back.colorspace_settings.name = "Non-Color"
a = np.empty(N * N * N * 4, np.float32); back.pixels.foreach_get(a)
out = ROOT / "build/pack/agx.lut"; out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(struct.pack("4f", N, LO, HI, 0) + (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
i = int((np.log2(0.18) - LO) / (HI - LO) * (N - 1)); print("middle gray ->", a.reshape(N, N * N, 4)[i, i * N + i])
