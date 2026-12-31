"""Fifteen small landscapes in one picture for the photo screen of the dining room. Cropped from media/tv-slides (Poly Haven, CC0). Three columns, five rows, upright 8 x 10 in with a thin white edge.
uv run -q --with pillow materials/print-dining-screen/draw.py"""
import pathlib
from PIL import Image, ImageOps
HERE = pathlib.Path(__file__).parent; T = HERE.parent.parent / "media/tv-slides"; CW, CH = 424, 530; A = Image.new("RGB", (CW * 3, CH * 5), "#e9e6df")
shots = [(1, .5), (6, .3), (9, .2), (4, .6), (11, .5), (3, .4), (7, .5), (2, .35), (12, .6), (8, .3), (5, .5), (10, .5), (13, .4), (9, .75), (6, .8)]
for i, (n, at) in enumerate(shots):
    im = Image.open(T / f"landscape-{n:02d}.jpg").convert("RGB"); im = ImageOps.fit(im, (CW - 14, CH - 14), Image.LANCZOS, centering=(at, .5))
    if i in (3, 8): im = ImageOps.colorize(ImageOps.grayscale(im), "#171513", "#efece4")
    A.paste(im, ((i % 3) * CW + 7, (i // 3) * CH + 7))
A.save(HERE / "color.jpg", quality=92)
