"""Pictures of the rec room: cut from frames of the owner's basement video, flattened, and cleaned of glare, or drawn here where no frame is good enough.
    uv run -q --with opencv-python-headless --with numpy --with pillow assets/rec-room-kit/art.py [id ...]"""
import json, pathlib, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT = pathlib.Path(__file__).resolve().parents[2]; ONLY = sys.argv[1:]
CUT, OWN = "Cut from the owner's wall art in the basement video and cleaned", "Drawn for this project by assets/rec-room-kit/art.py"
k = 1.92 / 0.8535
tile = lambda c, r, *q: [(x * k - (c * 1006 + 3) * 1.92, y * k - (3 + r * 590) * 1.92) for x, y in q]      # corners were read from contact sheets


def take(t, quad, w, h, ppm=1500):
    """A flat picture of w by h meters from the frame at t seconds."""
    a = cv2.imread(str(ROOT / f"build/frames/basement/{round(t * 2) + 1:04d}.jpg")); W, H = round(w * ppm), round(h * ppm); M = cv2.getPerspectiveTransform(np.float32(quad), np.float32([(0, 0), (W, 0), (W, H), (0, H)]))
    return cv2.warpPerspective(a, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def rect(a, box): H, W = a.shape[:2]; return slice(int(box[1] * H), int(box[3] * H)), slice(int(box[0] * W), int(box[2] * W))
def heal(a, *boxes, r=6):
    m = np.zeros(a.shape[:2], np.uint8)
    for b in boxes: m[rect(a, b)] = 255
    s = cv2.inpaint(a, m, r, cv2.INPAINT_TELEA); return s
def soft(a, b, box, edge=0.02):
    """b replaces a inside a box, with soft edges."""
    m = np.zeros(a.shape[:2], np.float32); m[rect(a, box)] = 1; s = max(3, int(edge * a.shape[1])) | 1; m = cv2.GaussianBlur(m, (s, s), 0)[..., None]; return (a * (1 - m) + b * m).astype(np.uint8)
def level(a, lo=1, hi=99, out=(14, 236), sat=1.0, sharp=0.5):
    f = a.astype(np.float32); L = f.mean(2); p, q = np.percentile(L, [lo, hi]); f = (f - p) / max(q - p, 1) * (out[1] - out[0]) + out[0]; g = f.mean(2, keepdims=True); f = g + (f - g) * sat; f = f + (f - cv2.GaussianBlur(f, (0, 0), 2)) * sharp; return np.clip(f, 0, 255).astype(np.uint8)
def even(a, s=0.18, amount=0.7):
    """Takes away slow changes of light over the picture."""
    f = a.astype(np.float32); b = cv2.GaussianBlur(f.mean(2), (0, 0), s * a.shape[1])[..., None]; return np.clip(f * (1 - amount + amount * b.mean() / np.maximum(b, 8)), 0, 255).astype(np.uint8)
def gray(a, tone=(0.93, 0.99, 1.04)): g = a.astype(np.float32).mean(2, keepdims=True); return np.clip(g * np.array(tone), 0, 255).astype(np.uint8)


def save(aid, a, w, h, source):
    if ONLY and aid not in ONLY: return
    d = ROOT / f"materials/art-{aid}"; d.mkdir(exist_ok=True); im = a if isinstance(a, Image.Image) else Image.fromarray(a[..., ::-1]); im = im.convert("RGB"); im.thumbnail((2048, 2048)); im.save(d / "color.jpg", quality=90)
    (d / "material.json").write_text(json.dumps({"id": f"art-{aid}", "about": "Picture on a wall of the rec room", "source": source, "license": "Owner's artwork, only for this walkthrough" if source.startswith("Cut") else "Original work", "size_m": [round(w, 4), round(h, 4)], "roughness": 0.6, "files": {"color": "color.jpg"}}, indent=2) + "\n"); print(aid, im.size)


def font(size, *names):
    import subprocess
    for n in names:
        f = subprocess.run(["fc-match", "-f", "%{file}", n], capture_output=True, text=True).stdout
        if f: return ImageFont.truetype(f, size)


def paper(W, H, color, seed=1, blotch=10):
    r = np.random.default_rng(seed); n = cv2.resize(r.normal(size=(12, 16)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * blotch + cv2.resize(r.normal(size=(90, 120)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * blotch * .35 + r.normal(size=(H, W)) * 2.2
    return Image.fromarray(np.clip(np.array(color, np.float32) + n[..., None] * np.array([1, .95, .8]), 0, 255).astype(np.uint8))


def clone(a, src, box, dx=0.0, dy=0.0):
    """Covers a box with a piece of src (from dx, dy further), blended into what is around it."""
    H, W = a.shape[:2]; x0, y0, x1, y1 = (int(v * n) for v, n in zip(box, (W, H, W, H))); sx, sy = int(dx * W), int(dy * H); sx, sy = min(max(sx, -x0), W - x1), min(max(sy, -y0), H - y1); p = src[y0 + sy:y1 + sy, x0 + sx:x1 + sx].copy(); return cv2.seamlessClone(p, a.copy(), np.full(p.shape[:2], 255, np.uint8), ((x0 + x1) // 2, (y0 + y1) // 2), cv2.NORMAL_CLONE)


# ---------------------------------------------------------------- the railroad map, whose title and emblem are replaced
m = take(209.5, [(406, 216), (1310, 12), (1282, 1012), (424, 782)], 1.42, 0.98, 1400); m = even(m, .22, .85); H_, W_ = m.shape[:2]; m = clone(m, m, (.40, .26, .485, .60), -.10)
m = level(m, 1.5, 97, (34, 232), 1.15, .7); cream = np.median(m[rect(m, (.60, .90, .72, .94))].reshape(-1, 3), 0); m = np.clip(m * (np.array((190, 212, 224)) / cream) ** .8, 0, 255); cream = np.median(m[rect(m, (.60, .90, .72, .94))].reshape(-1, 3), 0); fill = np.clip(cream + np.random.default_rng(3).normal(size=(H_, W_, 1)) * 2, 0, 255)
lum = m.astype(np.float32).mean((0, 1)); mask = np.zeros((H_, W_), np.float32); P_ = lambda *q: cv2.fillPoly(mask, [np.int32([(x * W_, y * H_) for x, y in q])], 1.0)
P_((0, 0), (1, 0), (1, .132), (0, .132)); P_((0, .56), (.05, .60), (.09, .68), (.17, .695), (.195, .74), (.20, .80), (.215, .90), (.27, 1), (0, 1)); P_((.85, .40), (1, .40), (1, .655), (.85, .655)); P_((.955, .2), (1, .2), (1, .7), (.955, .7)); P_((0, .1), (.022, .1), (.022, 1), (0, 1)); P_((0, .965), (1, .965), (1, 1), (0, 1)); mask = cv2.GaussianBlur(mask, (0, 0), 5)[..., None]; m = (m * (1 - mask) + fill * mask).astype(np.uint8)
im = Image.fromarray(m[..., ::-1]); d = ImageDraw.Draw(im); f = font(int(H_ * .083), "Liberation Sans:bold", "DejaVu Sans:bold"); t = "RAILROAD MAP OF THE STATES"; w = d.textlength(t, f); d.text(((W_ - w) / 2, H_ * .022), t, (196, 78, 58), f, stroke_width=2, stroke_fill=(90, 34, 28)); d.rectangle((W_ * .018, H_ * .128, W_ * .982, H_ * .972), outline=(70, 66, 60), width=2)
save("rec-room-rail-map", im, 1.42, 0.98, CUT + ". Title and emblem replaced")
# ---------------------------------------------------------------- the battlefield map on parchment: the southeast of the same sheet, printed in brown
W, H = 1100, 1460; P = paper(W, H, (186, 158, 122), 5, 8); g = np.asarray(im.crop((int(W_ * .47), int(H_ * .36), int(W_ * .80), int(H_ * .86))).convert("L").resize((940, 960), Image.LANCZOS)).astype(np.float32); g = np.clip(g / np.maximum(cv2.GaussianBlur(g, (0, 0), 25), 1), .35, 1.0) ** 1.3
p = np.asarray(P).astype(np.float32); p[170:1130, 80:1020] *= (g[..., None] * np.array([.95, .93, .9]) + .06); P = Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(P); ink, red = (58, 42, 32), (150, 48, 36)
f = font(56, "Liberation Serif:bold"); t = "CIVIL WAR BATTLEFIELDS 1861-1865"; f = font(int(56 * 760 / d.textlength(t, f)), "Liberation Serif:bold"); d.text((W / 2 - d.textlength(t, f) / 2, 92), t, red, f); d.rectangle((80, 170, 1020, 1130), outline=ink, width=4)
for x in (52, W - 122): [d.line((x, 92 + 7 * i, x + 70, 88 + 7 * i), red if i % 2 else (206, 186, 150), 5) for i in range(8)]; d.rectangle((x, 90, x + 28, 118), fill=(56, 62, 82))
f2 = font(26, "Liberation Serif:bold"); t = "CIVIL WAR CHRONOLOGICAL HISTORY"; d.text((W / 2 - d.textlength(t, f2) / 2, 1146), t, red, f2); r = np.random.default_rng(3)
for c in range(4):
    for i in range(20):
        x = 84 + c * 238; d.line((x, 1192 + i * 11, x + r.uniform(120, 216), 1192 + i * 11), (110, 86, 64), 2)
save("rec-room-battle-map", P, 0.55, 0.73, OWN + ", with a part of the owner's railroad map")
# ---------------------------------------------------------------- the constitution, first sheet
W, H = 1240, 1540; P = paper(W, H, (172, 140, 106), 9, 11); d = ImageDraw.Draw(P); ink = (66, 46, 32); f = font(118, "Z003", "URW Chancery L"); d.text((96, 76), "We the People", ink, f); f = font(23, "Z003", "URW Chancery L")
text = "of the United States, in Order to form a more perfect Union, establish Justice, insure domestic Tranquility, provide for the common defence, promote the general Welfare, and secure the Blessings of Liberty to ourselves and our Posterity, do ordain and establish this Constitution for the United States of America. Article I. Section 1. All legislative Powers herein granted shall be vested in a Congress of the United States, which shall consist of a Senate and House of Representatives. Section 2. The House of Representatives shall be composed of Members chosen every second Year by the People of the several States, and the Electors in each State shall have the Qualifications requisite for Electors of the most numerous Branch of the State Legislature. No Person shall be a Representative who shall not have attained to the Age of twenty five Years, and been seven Years a Citizen of the United States. The Congress shall have Power To lay and collect Taxes, Duties, Imposts and Excises, to pay the Debts and provide for the common Defence and general Welfare of the United States; To borrow Money on the credit of the United States; To regulate Commerce with foreign Nations, and among the several States; To establish Post Offices and post Roads; To promote the Progress of Science and useful Arts; ".split()
i = 0; y = 214
while y < H - 110:
    line = ""
    while d.textlength(line + text[i % len(text)], f) < W - 190: line += text[i % len(text)] + " "; i += 1
    d.text((92, y), line, (84, 60, 42), f); y += 27
    if i % 173 < 22: d.text((W / 2 - 60, y + 4), "Article." if y < 700 else "Section.", ink, font(32, "Z003")); y += 44
save("rec-room-constitution", P.filter(ImageFilter.GaussianBlur(.6)), 0.62, 0.77, OWN + ". Public domain text")
# ---------------------------------------------------------------- prints
a = even(take(227, tile(0, 0, (168, 8), (628, 32), (628, 338), (195, 391)), 0.98, 0.66), .2, .8); b = even(take(225, [(672, 44), (1390, 122), (1378, 616), (716, 720)], 0.98, 0.66), .2, .8)
a = clone(a, b, (.60, .50, .88, .68)); a = clone(a, a, (.38, .42, .575, .70), -.22, .02); a = clone(a, a, (.015, .42, .12, .62), .10, 0); a = clone(a, a, (.30, .60, .47, .795), -.16, 0); a = clone(a, a, (.55, .04, .97, .20), -.50, .03); a = clone(a, a, (.55, .68, .94, .80), -.42, -.02); save("rec-room-panorama", level(a[24:-12, 14:-22], .5, 98, (34, 222), 1.1, .7), 0.98, 0.66, CUT)
a = take(180, tile(2, 0, (1997, 91), (2252, 118), (2239, 291), (2006, 301)), 0.50, 0.37, 2000); a = clone(a, a, (.02, .035, .25, .13), .60, .0)[14:-14, 20:-20]; save("rec-room-gates", gray(level(even(a, .25, .6), 1, 98.5, (18, 226), 1, .7)), 0.50, 0.37, CUT)
a = take(251, tile(0, 1, (42, 625), (612, 613), (598, 820), (62, 791)), 1.00, 0.30, 1800); b = take(249, tile(2, 0, (1903, 170), (2201, 163), (2197, 290), (1908, 266)), 1.00, 0.30, 1800); b = np.clip((b.astype(np.float32) - b.mean((0, 1))) * (a.std((0, 1)) / b.std((0, 1))) + a.mean((0, 1)), 0, 255)
c = a.copy(); w = a.shape[1]; g = b.copy(); g[:, int(.70 * w):int(.80 * w)] = a[:, int(.80 * w):int(.90 * w)][:, :int(.80 * w) - int(.70 * w)]; c = soft(a, g, (.48, 0, .775, 1), .012); c = np.clip(c, 0, 255).astype(np.uint8); hor = c.copy(); top = np.median(c[rect(c, (.02, .28, .3, .40))].reshape(-1, 3), 0); hor[:int(.44 * c.shape[0])] = top; hor[int(.80 * c.shape[0]):] = top; c = soft(c, hor, (0, 0, 1, .42), .012); c = soft(c, hor, (0, .815, 1, 1), .012)
save("rec-room-city", gray(level(c, .5, 97, (14, 232), 1, .5), (1, 1, 1)), 1.00, 0.30, CUT + ", caption left out")
a = take(256, tile(1, 1, (1174, 690), (1348, 672), (1354, 832), (1185, 805)), 0.36, 0.27, 2200); s = np.median(a[rect(a, (.7, .84, .95, .95))].reshape(-1, 3), 0); q = a.copy(); q[int(.80 * a.shape[0]):] = s; a = soft(a, q, (0, .83, 1, 1), .012); a = clone(a, a, (.655, .02, .725, .46), .075); a[:int(.035 * a.shape[0])] = s; a[:, int(.985 * a.shape[1]):] = s; save("rec-room-canal", level(a, 1, 98, (20, 232), 1.0, .5), 0.36, 0.27, CUT + ", writing left out")
a = take(266.5, [(778, 292), (1362, 336), (1343, 700), (789, 722)], 0.44, 0.31, 2000); save("rec-room-street", gray(level(even(a, .25, .5), 1, 98, (18, 228), 1, 1.0)), 0.44, 0.31, CUT)
a = take(200, tile(0, 0, (318, 146), (567, 153), (558, 326), (318, 310)), 0.36, 0.26, 2200); b = take(201.5, tile(0, 1, (441, 666), (618, 676), (613, 805), (437, 813)), 0.36, 0.26, 2200); b = np.clip(b.astype(np.float32) * .9, 0, 255); a = soft(a, b, (-.1 + .1, 0, .24, 1), .05); a = clone(a, a, (.82, .94, .98, .995), -.3, 0); save("rec-room-tavern", level(a, .5, 99.5, (10, 222), 1.15, .5), 0.36, 0.26, CUT)
a = take(181.5, [(718, 354), (1167, 400), (1151, 679), (718, 740)], 0.50, 0.32, 2200); a = clone(a, a, (.0, .0, .055, .95), .06); save("rec-room-harbor", level(a, 1, 99, (16, 232), 1.1, .5), 0.50, 0.32, CUT)
a = take(181.5, [(1412, 642), (1640, 685), (1604, 940), (1404, 862)], 0.24, 0.20, 2600); save("rec-room-ships", gray(level(even(a, .3, .6), 1, 90, (24, 226), 1, .6)), 0.24, 0.20, CUT)
a = take(212, [(471, 88), (643, 107), (661, 311), (509, 324)], 0.25, 0.33, 2400); save("rec-room-tower", gray(level(a, 1, 98, (18, 230), 1, .7)), 0.25, 0.33, CUT)
a = take(198, [((x - 4) * 1.745, (y - 630) * 1.745) for x, y in ((617, 870), (708, 870), (702, 987), (611, 985))], 0.19, 0.235, 2600); save("rec-room-horse", level(a, 1, 99, (16, 226), 1.1, .5), 0.19, 0.235, CUT)
a = take(199.5, tile(2, 1, (1722, 642), (1829, 638), (1834, 803), (1722, 806)), 0.22, 0.32, 2400); w = a.shape[1]; c = int(.50 * w); right = a[:, c:]; a = np.concatenate([right[:, ::-1], right], 1); q = a.copy(); q[rect(a, (.2, .03, .8, .135))] = a[rect(a, (.2, .20, .8, .305))][:q[rect(a, (.2, .03, .8, .135))].shape[0]]; tan = np.median(a[rect(a, (.3, .20, .4, .26))].reshape(-1, 3), 0); a = soft(a, np.zeros_like(a) + tan, (.24, .055, .76, .13), .04); dk = np.median(a[rect(a, (.02, .4, .06, .6))].reshape(-1, 3), 0); a = soft(a, np.zeros_like(a) + dk, (0, .905, 1, 1), .02); save("rec-room-eagle", level(np.clip(a * np.array([.86, 1.03, 1.0]), 0, 255).astype(np.uint8), 1, 99, (18, 206), 1.0, .4), 0.22, 0.32, CUT + ", names left out")
# ---------------------------------------------------------------- flags of two centuries, and coins of the war
W, H = 1700, 400; P = paper(W, H, (192, 176, 144), 4, 6); d = ImageDraw.Draw(P); f = font(62, "Liberation Serif"); t = "THE HISTORY OF OLD GLORY"; d.text((W / 2 - d.textlength(t, f) / 2, 14), t, (58, 48, 40), f); R, B, C = (168, 62, 54), (58, 68, 96), (222, 212, 190); stars = [0, 13, 15, 20, 24, 28, 34, 38, 48, 50]
for i, n in enumerate(stars):
    x, y = 60 + (i % 5) * 324, 100 + (i // 5) * 145; w, h = 218, 116; [d.rectangle((x, y + h * j / 13, x + w, y + h * (j + 1) / 13), fill=R if j % 2 == 0 else C) for j in range(13)]; d.rectangle((x, y, x + w * .4, y + h * 7 / 13), fill=B); cols = max(1, round((n * 1.5) ** .5))
    if n == 0: d.line((x, y, x + w * .4, y + h * 7 / 13), C, 6); d.line((x + w * .4, y, x, y + h * 7 / 13), C, 6); d.line((x + w * .2, y, x + w * .2, y + h * 7 / 13), C, 14); d.line((x, y + h * .27, x + w * .4, y + h * .27), C, 14); d.line((x + w * .2, y, x + w * .2, y + h * 7 / 13), R, 7); d.line((x, y + h * .27, x + w * .4, y + h * .27), R, 7)
    for s in range(n): a_, b_ = s % cols, s // cols; rows = -(-n // cols); q = (x + w * .4 * (a_ + .5) / cols, y + h * 7 / 13 * (b_ + .5) / rows); d.ellipse((q[0] - 2.4, q[1] - 2.4, q[0] + 2.4, q[1] + 2.4), fill=C)
    [d.line((x + w + 14, y + 12 + 14 * j, x + w + 80, y + 12 + 14 * j), (120, 104, 82), 2) for j in range(7)]
save("rec-room-flags", P, 0.62, 0.146, OWN)
W, H = 560, 760; P = paper(W, H, (112, 32, 38), 8, 4); d = ImageDraw.Draw(P); top = paper(W, 300, (206, 192, 160), 9, 6); P.paste(top, (0, 0)); [d.line((40, 60 + 15 * i, r.uniform(430, 520), 60 + 15 * i), (110, 94, 74), 2) for i in range(14)]; f = font(34, "Liberation Serif:bold"); [d.text((W / 2 - d.textlength(t, f) / 2, y), t, (214, 178, 120), f) for t, y in (("CIVIL WAR", 322), ("150TH ANNIVERSARY", 360))]
for i in range(10): x, y = 96 + (i % 5) * 92, 452 + (i // 5) * 82; c = [(164, 104, 62), (182, 168, 146), (150, 92, 54)][i % 3]; d.ellipse((x - 30, y - 30, x + 30, y + 30), fill=tuple(int(v * .7) for v in c)); d.ellipse((x - 28, y - 29, x + 27, y + 26), fill=c); d.ellipse((x - 14, y - 16, x + 12, y + 14), fill=tuple(int(v * .86) for v in c))
for i, c in enumerate(((196, 176, 140), (92, 132, 116), (98, 124, 158))): x = 90 + i * 136; d.rectangle((x, 612, x + 104, 690), fill=(224, 216, 200)); d.rectangle((x + 8, 620, x + 96, 682), fill=c); d.polygon([(x + 14, 676), (x + 44, 640), (x + 90, 676)], fill=tuple(int(v * .7) for v in c))
save("rec-room-coins", P, 0.28, 0.38, OWN)
W, H = 940, 220; P = Image.new("RGB", (W, H), (84, 80, 76)); n = np.asarray(paper(W, H, (92, 87, 82), 12, 7)); P = Image.fromarray(n); d = ImageDraw.Draw(P); f = font(150, "Noto Sans Condensed:bold", "DejaVu Sans Condensed:bold"); t = "WELCOME"; d.text((W / 2 - d.textlength(t, f) / 2, 14), t, (206, 202, 192), f); save("rec-room-welcome", P, .47, .11, OWN)
def land(aid, n, box, w, h, bw):
    a = Image.open(ROOT / f"media/tv-slides/landscape-{n:02d}.jpg").convert("RGB"); x0, y0, x1, y1 = [v * q for v, q in zip(box, a.size * 2)]; c = (x1 - x0) * h / w; a = a.crop((round(x0), round(y0), round(x1), round(y0 + c))).resize((round(w * 2400), round(h * 2400)), Image.LANCZOS); b = np.asarray(a)[..., ::-1]
    src = {2: "secluded_beach", 7: "kiara_8_sunset", 11: "", 12: ""}[n]; save(aid, gray(level(b, .5, 99.5, (20, 226), 1, .3), (1, 1, 1)) if bw else b, w, h, "Photograph from polyhaven.com (CC0), landscape-%02d of media/tv-slides, in place of a family picture" % n)
land("rec-room-valley", 7, (.05, .1, .85, 1), .34, .23, True); land("rec-room-shore", 2, (.05, .05, .9, 1), .15, .10, False); land("rec-room-hill", 12, (.0, .0, .9, 1), .16, .11, False)
