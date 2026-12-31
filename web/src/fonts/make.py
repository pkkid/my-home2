"""Makes the small fonts of the first screen and the note on the fridge: uv run --with fonttools --with brotli web/src/fonts/make.py

Fetches the originals, keeps only the plain Latin letters, digits, and signs, and only the weights in use. The license reserves the name
of one font for the original, so the changed copies carry names of their own.
"""
import io, pathlib, urllib.request
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = pathlib.Path(__file__).parent
FROM = "https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl/"
FONTS = {      # file and new name: where it comes from, the weights to keep, its license
    ("title", "Suburbia Title"): ("marcellus/Marcellus-Regular.ttf", None, "marcellus/OFL.txt"),
    ("text", "Suburbia Text"): ("sofiasanscondensed/SofiaSansCondensed%5Bwght%5D.ttf", (500, 600), "sofiasanscondensed/OFL.txt"),
    ("hand", "Suburbia Hand"): ("patrickhand/PatrickHand-Regular.ttf", None, "patrickhand/OFL.txt"),
}

NAMES = [*range(0xC0, 0x180), *range(0x1E80, 0x1E86), *range(0x1EA0, 0x1EFA)]      # letters with accents, because visitors write their names into the log book


def fetch(path):
    with urllib.request.urlopen(FROM + path) as r:
        return r.read()


for (file, name), (source, weights, license) in FONTS.items():
    font = TTFont(io.BytesIO(fetch(source)))
    if weights:
        font = instancer.instantiateVariableFont(font, {"wght": weights})
    options = Options()
    options.flavor = "woff2"
    options.hinting = False
    options.layout_features = ["kern", "mark", "liga"]
    options.name_IDs = [0, 1, 2, 3, 4, 6, 13, 14]
    keep = Subsetter(options)
    keep.populate(unicodes=[*range(0x20, 0x7F), 0xA0, 0x2019, *(NAMES if file == "hand" else [])])
    keep.subset(font)
    for id, text in {1: name, 3: name, 4: name, 6: name.replace(" ", "")}.items():
        font["name"].setName(text, id, 3, 1, 0x409)
    font.flavor = "woff2"
    font.save(HERE / f"{file}.woff2")
    (HERE / f"{file}-license.txt").write_bytes(fetch(license))
    print(file, (HERE / f"{file}.woff2").stat().st_size // 1024, "KB")
