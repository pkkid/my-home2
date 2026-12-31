"""Makes a small copy of every large texture, taken from its own smaller levels, and a rough one of the same size where the picture itself is small but heavy. The browser opens the house
with these and swaps in the sharp ones while the visitor already walks."""
import json, pathlib, subprocess, tempfile
import cv2
from textures import KTX, ROUGH, create

SIDE, HEAVY = 256, 10000      # after changing this or ROUGH, delete the -small files in build/pack/materials


def preview(f):
    """color.ktx2 to color-small.ktx2. Returns False if the picture is light enough already."""
    small = f.with_name(f.stem + "-small.ktx2")
    head = json.loads(subprocess.run([str(KTX), "info", "--format", "mini-json", str(f)], check=True, capture_output=True, text=True).stdout)["header"]; fine = head["supercompressionScheme"] != "KTX_SS_BASIS_LZ"
    level, side = 0, max(head["pixelWidth"], head["pixelHeight"])
    while side > SIDE: side //= 2; level += 1
    if level < 1 and not (fine and f.stat().st_size > HEAVY): small.unlink(missing_ok=True); return False
    if small.exists() and small.stat().st_mtime >= f.stat().st_mtime: return True
    with tempfile.TemporaryDirectory() as t:
        png = pathlib.Path(t) / "level.png"
        subprocess.run([str(KTX), "extract", "--transcode", "rgba8", "--level", str(level), str(f), str(png)], check=True, capture_output=True)
        create(cv2.imread(str(png), cv2.IMREAD_COLOR), small, "color" in f.stem, ROUGH)
    return True
