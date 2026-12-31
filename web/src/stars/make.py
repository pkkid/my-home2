#!/usr/bin/env python3
"""Makes what the telescope shows at night: stars.bin, moon.webp, and names.json.

    uv run --with numpy --with pillow web/src/stars/make.py

The sources are downloaded once into build/tmp/stars. Where they come from and their terms are in README.md.
The sky is the one of a mid-May evening at 10 pm, far from any real place: 40 degrees north, a round number, and north is where the front door looks.
Everything is worked out for that one moment, so the browser needs no astronomy, and stars below the horizon are left out.
"""
import gzip, io, json, math, pathlib, sys, urllib.request
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent; TMP = HERE.parents[2] / "build" / "tmp" / "stars"
STARS, MOON = "https://vizier.cfa.harvard.edu/ftp/cats/V/145/sky2kv5.dat.gz", "https://svs.gsfc.nasa.gov/vis/a000000/a004700/a004720/lroc_color_poles_8k.tif"
LAT, HOUR = math.radians(40), 12.6      # latitude, and the right ascension that stands in the south at that time
FAINTEST, LOWEST = 8.6, 2               # magnitude, and height above the horizon in degrees. Trees hide the rest

NAMED = {4301: "Dubhe", 4295: "Merak", 4554: "Phecda", 4660: "Megrez", 4905: "Alioth", 5054: "Mizar", 5062: "Alcor", 5191: "Alkaid", 424: "Polaris, the North Star", 5563: "Kochab", 5735: "Pherkad", 5291: "Thuban", 5340: "Arcturus", 5506: "Izar", 5602: "Nekkar",
         5235: "Muphrid", 5056: "Spica", 4825: "Porrima", 4932: "Vindemiatrix", 4540: "Zavijava", 3982: "Regulus", 4057: "Algieba", 4534: "Denebola", 4357: "Zosma", 4359: "Chertan", 2990: "Pollux", 2891: "Castor", 2943: "Procyon", 3748: "Alphard", 5793: "Alphecca", 7001: "Vega",
         7924: "Deneb", 6556: "Rasalhague", 6406: "Rasalgethi", 6148: "Kornephoros", 6705: "Eltanin", 6536: "Rastaban", 4915: "Cor Caroli", 1708: "Capella", 2088: "Menkalinan", 6134: "Antares", 5953: "Dschubba", 5984: "Acrab", 5531: "Zubenelgenubi", 5685: "Zubeneschamali",
         5854: "Unukalhai", 4662: "Gienah", 4757: "Algorab", 4786: "Kraz", 7417: "Albireo", 7796: "Sadr", 8974: "Errai", 8162: "Alderamin", 3569: "Talitha", 4069: "Tania Australis", 3323: "Muscida"}
# name, right ascension in hours, declination in degrees, how close to its middle one has to look, and the widest view it is a name for, both in degrees
SHAPES = [("The Big Dipper", 12.35, 55.5, 8, 90), ("The Little Dipper", 15.7, 78, 6, 90), ("Leo, the Lion", 10.7, 17, 8, 90), ("Boötes, the Herdsman", 14.7, 29, 7, 90), ("The Northern Crown", 15.7, 28, 4, 90), ("Hercules", 16.9, 34.5, 6, 90), ("Corvus, the Crow", 12.4, -19.5, 5, 90),
          ("Virgo", 13.1, 0, 7, 90), ("Lyra, the Lyre", 18.85, 36, 4, 90), ("Draco, the Dragon", 17.3, 57, 6, 90), ("Gemini, the Twins", 7.2, 26, 7, 90), ("Libra, the Scales", 15.2, -14, 5, 90), ("The Beehive, a star cluster", 8.672, 19.67, 1.2, 14), ("The Coma star cluster", 12.42, 26, 2.5, 25)]
# Made up, but on the path that planets take
THINGS = {"jupiter": (9.65, 14.6), "saturn": (13.42, -6.4), "globe": (16.695, 36.46), "ring": (18.893, 33.03)}

# How the stars of a figure are joined, as right ascension in hours and declination. Each corner is moved onto the catalog's star nearby
LINES = {
    "The Big Dipper": [[(12.257, 57.03), (11.062, 61.75), (11.031, 56.38), (11.897, 53.69), (12.257, 57.03), (12.900, 55.96), (13.399, 54.93), (13.792, 49.31)]],
    "The Little Dipper": [[(2.530, 89.26), (17.537, 86.59), (16.766, 82.04), (15.734, 77.79), (14.845, 74.16), (15.345, 71.83), (16.292, 75.76), (15.734, 77.79)]],
    "Leo, the Lion": [[(9.764, 23.77), (9.879, 26.01), (10.278, 23.42), (10.333, 19.84), (10.122, 16.76), (10.139, 11.97), (11.237, 15.43), (11.818, 14.57), (11.235, 20.52), (10.333, 19.84)], [(11.235, 20.52), (11.237, 15.43)]],
    "Boötes, the Herdsman": [[(14.261, 19.18), (14.750, 27.07), (15.258, 33.31), (15.032, 40.39), (14.535, 38.31), (14.531, 30.37), (14.261, 19.18), (13.911, 18.40)], [(14.261, 19.18), (14.686, 13.73)]],
    "The Northern Crown": [[(15.549, 31.36), (15.464, 29.11), (15.578, 26.71), (15.712, 26.30), (15.827, 26.07), (15.960, 26.88), (16.024, 29.85)]],
    "Hercules": [[(17.005, 30.93), (16.688, 31.60), (16.715, 38.92), (17.251, 36.81), (17.005, 30.93), (17.251, 24.84), (17.244, 14.39)], [(16.688, 31.60), (16.504, 21.49), (16.365, 19.15)], [(16.715, 38.92), (16.568, 42.44), (16.329, 46.31)], [(17.251, 36.81), (17.658, 46.01)]],
    "Corvus, the Crow": [[(12.263, -17.54), (12.498, -16.52), (12.573, -23.40), (12.169, -22.62), (12.263, -17.54)]],
    "Virgo": [[(13.420, -11.16), (13.166, -5.54), (12.694, -1.45), (12.927, 3.40), (13.036, 10.96)], [(12.694, -1.45), (12.332, -0.67), (11.845, 1.76)]],
    "Lyra, the Lyre": [[(18.616, 38.78), (18.746, 37.61), (18.835, 33.36), (18.982, 32.69), (18.908, 36.90), (18.746, 37.61)]],
    "Draco, the Dragon": [[(17.538, 55.18), (17.507, 52.30), (17.943, 51.49), (17.892, 56.87), (17.538, 55.18)], [(17.892, 56.87), (19.209, 67.66), (19.803, 70.27), (18.351, 72.73), (17.146, 65.71), (16.400, 61.51), (16.031, 58.57), (15.415, 58.97), (14.073, 64.38), (12.558, 69.79), (11.523, 69.33)]],
    "Gemini, the Twins": [[(6.383, 22.51), (6.732, 25.13), (7.186, 30.25), (7.577, 31.89), (7.755, 28.03), (7.599, 26.90), (7.335, 21.98), (7.068, 20.57), (6.628, 16.40)]]}


def there(ra, dec):
    """Right ascension and declination in radians to height and direction. The direction counts from the front door's side (north) by the left (east)."""
    h = math.radians(HOUR * 15) - ra; up = np.sin(LAT) * np.sin(dec) + np.cos(LAT) * np.cos(dec) * np.cos(h)
    return np.arcsin(np.clip(up, -1, 1)), np.arctan2(-np.cos(dec) * np.sin(h), np.sin(dec) * np.cos(LAT) - np.cos(dec) * np.cos(h) * np.sin(LAT)) % (2 * np.pi)


def fetch(url):
    f = TMP / url.rsplit("/", 1)[1]; TMP.mkdir(parents=True, exist_ok=True)
    if not f.exists(): f.write_bytes(urllib.request.urlopen(url, timeout=300).read())
    return f


def stars():
    rows, known = [], {}; num = lambda s: float(s) if s.strip() else None
    for line in gzip.open(fetch(STARS)):
        s = line.decode("latin1"); mag = num(s[232:238]); mag = num(s[238:243]) if mag is None else mag
        if mag is None or mag > FAINTEST: continue
        ra = math.radians(15 * (int(s[118:120]) + int(s[120:122] or 0) / 60 + float(s[122:129]) / 3600)); dec = math.radians(int(s[130:132]) + int(s[132:134] or 0) / 60 + float(s[134:140]) / 3600) * (-1 if s[129] == "-" else 1)
        color = num(s[258:264])
        if color is None: color = {"O": -.3, "B": -.15, "A": .08, "F": .42, "G": .72, "K": 1.15, "M": 1.6}.get((s[304:334].strip() or s[336:339].strip() or "F")[0], .6)
        rows.append((ra, dec, mag, color)); hr = s[63:67].strip()
        if hr and int(hr) in NAMED and (int(hr) not in known or mag < known[int(hr)][2]): known[int(hr)] = (ra, dec, mag, s[98:108].strip())
    a = np.array(rows); alt, az = there(a[:, 0], a[:, 1]); up = alt > math.radians(LOWEST); alt, az, mag, color = alt[up], az[up], a[up, 2], a[up, 3]
    # Sorted by height, so that the steps between them are small. Every kind of number stands by itself, high bytes and low bytes apart, which packs best.
    # 24 bits for the direction and the height, a tenth of an arc second. Magnitudes in steps of 0.04 from -2, colors in steps of 0.01 from -0.4.
    o = np.argsort(alt, kind="stable"); n = len(o); h = np.round(alt[o] / (math.pi / 2) * (2**24 - 1)).astype(np.int64); d = np.round(az[o] / (2 * math.pi) * (2**24 - 1)).astype(np.int64); step = np.diff(h, prepend=0); assert step.max() < 2**24
    planes = [step & 255, step >> 8 & 255, step >> 16, d & 255, d >> 8 & 255, d >> 16, np.clip(np.round((mag[o] + 2) / .04), 0, 255), np.clip(np.round((color[o] + .4) / .01), 0, 255)]
    (HERE / "stars.bin").write_bytes(gzip.compress(np.array([n], "<u4").tobytes() + b"".join(p.astype(np.uint8).tobytes() for p in planes), 9, mtime=0))
    print(n, "stars", (HERE / "stars.bin").stat().st_size, "bytes"); print("not in the catalog:", [NAMED[k] for k in NAMED if k not in known])
    return known


def names(known):
    look = lambda ra, dec: [round(float(math.degrees(v)), 3) for v in there(ra, dec)]; out = {"stars": [], "shapes": [], "things": {}}
    for k, (ra, dec, mag, bayer) in known.items():
        q = look(ra, dec)
        if q[0] > LOWEST: out["stars"].append([NAMED[k], *q]); print(f"{NAMED[k]:26} {bayer:12} {mag:5.2f}  height {q[0]:5.1f}  direction {q[1]:5.1f}")
    for n, ra, dec, near, wide in SHAPES:
        q = look(math.radians(ra * 15), math.radians(dec)); print(n, q)
        if q[0] > LOWEST: out["shapes"].append([n, *q, near, wide])
    for n, (ra, dec) in THINGS.items(): out["things"][n] = look(math.radians(ra * 15), math.radians(dec)); print(n, out["things"][n])
    (HERE / "names.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n")


def lines():
    """The lines of LINES as heights and directions, added to names.json. Every corner has to be a star that can be seen without a telescope."""
    b = gzip.decompress((HERE / "stars.bin").read_bytes()); n = int(np.frombuffer(b[:4], "<u4")[0]); p = np.frombuffer(b, np.uint8, offset=4).reshape(8, n).astype(np.int64); alt = np.cumsum(p[0] | p[1] << 8 | p[2] << 16) / (2**24 - 1) * math.pi / 2; az = (p[3] | p[4] << 8 | p[5] << 16) / (2**24 - 1) * 2 * math.pi
    bright = p[6] * .04 - 2 < 5.2; alt, az = alt[bright], az[bright]; out, worst = {}, 0
    for name, parts in LINES.items():
        for part in parts:
            row = []
            for ra, dec in part:
                h, d = there(math.radians(ra * 15), math.radians(dec))
                if math.degrees(h) < LOWEST + .5: continue
                off = np.degrees(np.arccos(np.clip(np.sin(alt) * np.sin(h) + np.cos(alt) * np.cos(h) * np.cos(az - d), -1, 1))); i = int(off.argmin()); worst = max(worst, off[i])
                if off[i] > .15: raise SystemExit(f"{name}: no star at {ra}, {dec}, the closest is {off[i]:.2f} degrees away")
                row.append([round(float(math.degrees(alt[i])), 2), round(float(math.degrees(az[i])), 2)])
            if len(row) > 1: out.setdefault(name, []).append(row)
    f = HERE / "names.json"; all_ = json.loads(f.read_text()); all_["lines"] = out; f.write_text(json.dumps(all_, ensure_ascii=False, separators=(",", ":")) + "\n"); print(len(out), "figures, corners at most", round(worst, 3), "degrees from their star")


def moon(size=1600):
    """The near side as seen from here, evenly lit, as a full moon is. A little less contrast than the map, which shows it without any glare."""
    Image.MAX_IMAGE_PIXELS = None; m = np.asarray(Image.open(fetch(MOON)).convert("RGB"), float) / 255; H, W, _ = m.shape; out, size = size, size * 2
    y, x = np.mgrid[0:size, 0:size]; x = (x + .5) / size * 2.02 - 1.01; y = 1.01 - (y + .5) / size * 2.02; r = np.hypot(x, y); k = np.minimum(1, .9995 / np.maximum(r, 1e-6)); x, y = x * k, y * k; z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
    u = (np.arctan2(x, z) / (2 * np.pi) + .5) * W - .5; v = (.5 - np.arcsin(y) / np.pi) * H - .5; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = (u - i)[..., None], (v - j)[..., None]; at = lambda q, p: m[np.clip(p, 0, H - 1), q % W]
    c = (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b
    Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)).resize((out, out), Image.LANCZOS).save(HERE / "moon.webp", quality=84, method=6); print("moon", (HERE / "moon.webp").stat().st_size, "bytes")


if __name__ == "__main__":
    if sys.argv[1:] != ["lines"]: names(stars()); moon()      # "lines" alone needs no download
    lines()
