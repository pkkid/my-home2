"""Wall pictures made from the owner's straight-on photos in reference/artwork/. They replace the ones that pictures.py made from the videos.

  python assets/art-kit/photos.py [name ...]      writes materials/art-<name>/

Where glass mirrors a window or the photographer, the slow light and shade comes from the older picture in build/art/video/<name>.jpg (the output of
pictures.py, made from many frames in which reflections come and go) and only the fine detail from the photo. Needs opencv-python-headless, numpy,
scipy, pillow. The photos are private, so this runs only on the owner's computer.
"""
import sys
import cv2, numpy as np
from PIL import Image
import photo, pictures as p, video as v
from pictures import mask_of, rect, ellipse, heal, tone, paper, rgb, write

ROOT = photo.ROOT; SHOW = {}; MINE = ("the owner's wall art, from a straight-on photo, cropped to the picture", "owner's artwork, only for this walkthrough")
BOTH = ("the owner's wall art, from a straight-on photo and video frames, cropped to the picture", MINE[1])
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); lin = lambda a: v.linear(v.to8(a))


def take(name, corners, size, ppm=2048, frame=0.0, **kw):
    """The flat picture. frame: width of a frame around it, whose outer edge the corners mark. size is the picture without the frame."""
    p.PPM = ppm; f = frame; a = photo.flat("artwork/" + name, corners, (size[0] + 2 * f, size[1] + 2 * f), ppm, **kw); c = round(f * ppm); a = a[c:a.shape[0] - c, c:a.shape[1] - c]
    return cv2.resize(a, (round(size[0] * ppm), round(size[1] * ppm)), interpolation=cv2.INTER_AREA)


def before(aid, a, box=(0, 0, 1, 1)):
    """The older picture, laid exactly over the photo and with the same overall color."""
    o = np.asarray(Image.open(ROOT / f"build/art/video/{aid}.jpg").convert("RGB")).astype(np.float32) / 255; h, w = a.shape[:2]; o = cv2.resize(o, (w, h), interpolation=cv2.INTER_CUBIC); k = 512 / max(w, h); s = (round(w * k), round(h * k))
    G, O = (cv2.createCLAHE(3.0, (6, 6)).apply(cv2.cvtColor(v.to8(cv2.resize(x, s, interpolation=cv2.INTER_AREA)), cv2.COLOR_RGB2GRAY)) for x in (a, o))
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f = d.calc(G, O, None); f = np.dstack([blur(cv2.medianBlur(f[..., i], 5), 14) for i in (0, 1)]); f = cv2.resize(f, (w, h)) / k
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); o = np.clip(cv2.remap(o, gx + f[..., 0], gy + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT), 0, 1); A, B = lin(a), lin(o); return v.encode(B * np.median(A.reshape(-1, 3), 0) / np.maximum(np.median(B.reshape(-1, 3), 0), 1e-4)).astype(np.float32)


def calm(a, old, slow=45, soft=(), gone=(), fast=5, edge=8):
    """Light and shade from the older picture. Where the photo mirrors something (soft) the older one counts down to much finer detail, and what is covered (gone) is all from it."""
    A, B = lin(a), lin(old); out = A * (blur(B, slow) + .004) / (blur(A, slow) + .004)
    if soft: m = blur(mask_of(a.shape, soft).astype(np.float32) / 255, edge * 1.5)[..., None]; fine = A * (blur(B, fast) + .006) / (blur(A, fast) + .006); out = out * (1 - m) + fine * m
    if gone: m = blur(mask_of(a.shape, gone).astype(np.float32) / 255, edge)[..., None]; out = out * (1 - m) + B * m
    return v.encode(out).astype(np.float32)


def balance(a, name, box, paint, level=1.0):
    """Takes the color of the room light out. box: a place on the wall or a mat in the photo, in thousandths, whose real color is paint."""
    q = photo.load(name); h, w = q.shape[:2]; m = np.median(lin(q[int(box[1] * h / 1000):int(box[3] * h / 1000), int(box[0] * w / 1000):int(box[2] * w / 1000)].astype(np.float32) / 255).reshape(-1, 3), 0); g = lin(rgb(paint)[None, None])[0, 0] / m * level
    return v.encode(p.soft(lin(a) * g)).astype(np.float32)


def cover(a, poly, paint, grain=.006, edge=2):
    """Plain paper over a place."""
    m = blur(mask_of(a.shape, [poly]).astype(np.float32) / 255, edge)[..., None]; return a * (1 - m) + rgb(paint) * (1 + grain * p.noise(a.shape[:2], 5, 2, 2)[..., None]) * m


def done(aid, a, size, source=MINE, **kw): SHOW[aid] = a; write(aid, a, size, source, **kw)


# ---------------------------------------------------------------- main floor

def foyer_lighthouse():
    s = (.827, .227); a = take("foyer-lighthouse", [(163.6, 375.8), (844.3, 366.3), (822.3, 638.1), (180.5, 591.4)], s, reach=6, edge=.0015); o = before("foyer-lighthouse", a)
    a = calm(a, o, 40, [rect(.30, -.05, .60, .55), rect(.60, -.05, 1.05, .35), rect(.84, .35, 1.05, .75), rect(-.05, .75, .16, 1.05)], [rect(.905, .50, 1.02, .98), rect(.375, .10, .475, .50), rect(-.02, .87, .11, 1.02)]); done("foyer-lighthouse", a, s, BOTH, roughness=.55)


def dining_blossom():
    for k, c, s in ((1, [(59.8, 223.3), (339.6, 233.6), (337.2, 753.0), (71.3, 751.5)], (.374, .592)), (2, [(360.9, 230.8), (625.2, 237.1), (618.6, 753.3), (363.0, 750.5)], (.403, .592)), (3, [(649.2, 236.6), (904.1, 243.3), (887.0, 748.9), (639.9, 751.8)], (.398, .592))):
        a = take("dining-blossom-1-2-3", c, s, reach=6, edge=.0015); done(f"dining-blossom-{k}", balance(a, "artwork/dining-blossom-1-2-3", (300, 60, 700, 130), "#dedcd8", .92), s, roughness=.7)


ORANGE, VIOLET = [(.050, .367), (.43, .495), (.444, .752), (.187, .55)], [(.80, .126), (.916, .214), (.744, .175)]
GREEN = [(-.02, .385), (.0, .385), (.080, .483), (.322, .715), (.288, .727), (.079, .636), (.059, .666), (.258, .758), (.062, 1.02), (-.02, 1.02)]     # half hidden behind a mirrored window


def dining_geometric():
    """Every shape is one color of paint. Its shade comes from the photo without what the glass mirrors, its brush marks stay."""
    s = (.292, .399); a = take("dining-geometric", [(358.8, 341.5), (656.9, 343.0), (652.0, 631.1), (372.6, 637.9)], s, reach=6, edge=.001); a = balance(a, "artwork/dining-geometric", (380, 180, 620, 240), "#dedcd8", 1.02); h, w = a.shape[:2]; b = cv2.bilateralFilter(a, 9, .08, 5)
    hi, lo = b.max(2), b.min(2); m = ((hi - lo > .20 * hi) | (hi < .45)).astype(np.uint8); green = mask_of(a.shape, [GREEN]) > 0; m[int(.36 * h):, :int(.33 * w)][~green[int(.36 * h):, :int(.33 * w)] & (b[..., 1] > b[..., 0])[int(.36 * h):, :int(.33 * w)]] = 0; m[green | (mask_of(a.shape, [ORANGE, VIOLET]) > 0)] = 1; m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5))), cv2.MORPH_CLOSE, np.ones((9, 9))); m[:, :int(.33 * w)][mask_of(a.shape, [GREEN])[:, :int(.33 * w)] == 0] &= (b[..., 1] < 1.1 * b[..., 0])[:, :int(.33 * w)][mask_of(a.shape, [GREEN])[:, :int(.33 * w)] == 0] | (np.arange(h)[:, None] < .36 * h)[:, [0] * int(.33 * w)][mask_of(a.shape, [GREEN])[:, :int(.33 * w)] == 0]
    n, L, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); out = np.ones_like(a) * rgb("#e6e5e0"); A = lin(a); grain = p.noise((h, w), 6, 3, 3); y = A @ np.array([.3, .5, .2], np.float32)
    for i in range(1, n):
        if st[i, 4] < 700: continue
        e = 1 - (L == i).astype(np.uint8); q, holes, hs, _ = cv2.connectedComponentsWithStats(e, connectivity=4)
        for t in range(1, q):
            if hs[t, 4] < 2500: e[holes == t] = 0
        e = 1 - e; e = (blur(e.astype(np.float32), 3) > .5).astype(np.uint8); inner = cv2.erode(e, np.ones((9, 9))) > 0; c = np.median(A[inner], 0); k = e.astype(np.float32); slow = blur(y * k, 6) / np.maximum(blur(k, 6), 1e-3); fine = np.clip(y / np.maximum(slow, .01), .90, 1.10); broad = 1 + .14 * p.noise((h, w), 110, 30 + i, 3) + .10 * blur(p.noise((h, w), 26, 60 + i, 2), 3)
        col = v.encode(np.clip(c[None, None] * (fine * broad)[..., None], .002, .85)); t = np.clip(blur(k, 1.4) * 1.8 - .4, 0, 1)[..., None]; out = out * (1 - t) + col * t
    done("dining-geometric", out * (1 + .008 * grain[..., None]), s, roughness=.8, note="what the glass mirrors is gone")


PINS = [(.098, .235, .158, .325), (.150, .335, .185, .365), (.170, .40, .225, .46), (.200, .255, .310, .47), (.44, .245, .565, .335), (.655, .38, .705, .435), (.730, .315, .830, .400), (.730, .37, .80, .54), (.812, .285, .878, .375), (.33, .53, .375, .60)]


def dining_map():
    s = (.861, .571); a = take("dining-world-map", [(214, 262), (811.5, 258), (828, 784), (209.5, 800)], s, reach=14, edge=.004); h, w = a.shape[:2]; A = lin(a); g = A.mean(2)
    fit = (.4635, .5095, .4829, -.3789, -.1642, .0016)      # the coasts of a public domain map, laid over the picture by hand and by search, to know what is sea
    ice = np.arange(h)[:, None] / h > .80; land = np.maximum(cv2.dilate(p.coast(w, h, fit), np.ones((17, 17))), ice * 1.0).astype(np.float32); sea = (1 - land); low = blur(g, 2); veil = sum(z_ * blur(low * sea, t) for z_, t in ((1, 22), (.02, 80), (1e-4, 260))) / np.maximum(sum(z_ * blur(sea, t) for z_, t in ((1, 22), (.02, 80), (1e-4, 260))), 1e-9)
    x = np.clip(g - veil, -.004, 1); haze = np.clip((veil - .045) / .06, 0, 1); gain = np.clip(1 - 1.6 * np.maximum(veil - .02, 0), .45, 1); x = x * (1 - .75 * haze * sea)
    a = np.repeat(v.encode(np.clip(.020 + x * 1.15 / gain, .004, .5))[..., None], 3, 2).astype(np.float32) * np.array([1.0, 1.0, 1.02], np.float32)
    a = heal(a, rect(.905, .925, 1.01, 1.01), (-.13, .0), soft_edge=6)
    pins = mask_of(a.shape, [rect(*q) for q in PINS]).astype(np.float32) / 255; ground = blur(p.coast(w, h, fit), 1.2)      # pins that somebody stuck into places. Nobody needs to know which: plain land and sea instead
    y = blur(a[..., 0], 1.5); fill = 0
    for part, m, soft_ in ((ground, cv2.erode((ground > .9).astype(np.uint8), np.ones((5, 5))), 34), (1 - ground, cv2.erode((ground < .1).astype(np.uint8), np.ones((9, 9))), 40)):
        m = m * (pins < .5) * 1.0; m = m.astype(np.float32); tone_ = sum(k * blur(y * m, t) for k, t in ((1, soft_), (.01, 160))) / np.maximum(sum(k * blur(m, t) for k, t in ((1, soft_), (.01, 160))), 1e-6); relief = .16 * p.noise((h, w), 46, 5, 5) + .10 * p.noise((h, w), 9, 6, 3) if part is ground else .03 * p.noise((h, w), 12, 7, 3); fill = fill + part * tone_ * (1 + relief)
    e = np.clip(blur(pins, 7), 0, 1)[..., None]; a = a * (1 - e) + (fill[..., None] * np.array([1.0, 1.0, 1.02], np.float32)) * e
    done("dining-world-map", a, s, roughness=.75, note="pins and small figures removed")


def kitchen_sunflowers(): s = (.21, .261); a = take("kitchen-sunflowers", [(178.9, 178.9), (839.8, 176.2), (829.7, 823.3), (142.4, 798.9)], s, reach=6, edge=.001); done("kitchen-sunflowers", paper(a, "#e9e7e1", sat=.2), s, roughness=.75)


def nook_botanicals():
    p.PPM = 2048; old = lambda work, page: (f"{work}, from a German atlas of medicinal plants of 1887, scan: {page}", "Public domain"); page = "https://commons.wikimedia.org/wiki/File:"
    p.PPM = 2048; done("nook-botanical-1", p.scan("olive", (.262, .348), (.035, .045, .975, .915)), (.262, .348), old("olive, colored plate", page + "Olea_europaea_-_K%C3%B6hler%E2%80%93s_Medizinal-Pflanzen-229.jpg"), roughness=.7)
    done("nook-botanical-4", p.scan("pepper", (.262, .359), (.045, .03, .97, .93)), (.262, .359), old("pepper, colored plate", page + "Capsicum_annuum_-_K%C3%B6hler%E2%80%93s_Medizinal-Pflanzen-027.jpg"), roughness=.7)
    for k, c, s in ((2, [(587.3, 289.8), (867.3, 291.2), (826.5, 553.2), (572.5, 547.8)], (.262, .348)), (3, [(254.1, 614.3), (491.5, 615.2), (492.9, 814.0), (276.7, 810.8)], (.262, .359))):
        a = take("nook-botanical-1-2-3-4", c, s, reach=6, edge=.0035); a = paper(a, sat=.16)
        if k == 2: a = cover(a, [(.10, .60), (.150, .585), (.222, .575), (.212, .66), (.225, .69), (.185, .745), (.10, .76)], "#e6e4de")     # a window in the glass
        done(f"nook-botanical-{k}", tone(a, 1.05, .02, 1.08), s, roughness=.7)


def half_bath():
    s = (.305, .305); one, two = "half-bath-black-stones-bamboo", "half-bath-pebble-arc-yellow-flowers"
    for aid, n, c, box in (("black-stones", one, [(426.9, 231.1), (789.7, 214.3), (781.9, 492.3), (430.6, 490.2)], (480, 120, 700, 190)), ("bamboo", one, [(226.8, 531.8), (552.5, 534.6), (551.1, 788.4), (234.1, 769.7)], (600, 560, 700, 700)), ("pebble-arc", two, [(386.3, 237.8), (710.7, 255.4), (709.9, 496.2), (393.8, 499.8)], (400, 120, 700, 200)), ("yellow-flowers", two, [(174.5, 555.7), (523.1, 537.4), (541.3, 779.3), (200.4, 818.4)], (600, 560, 700, 700))):
        a = take(n, c, s, reach=6, edge=.002); done(f"half-bath-{aid}", balance(a, "artwork/" + n, box, "#b9caca", .95), s, roughness=.7)


# ---------------------------------------------------------------- living room and loft

def living_blossom():
    """The things on the piano stood in front of the lower edge: there the ground from right above goes on."""
    for k, c, s, hide in ((1, [(14.3, 195.5), (312.5, 186.5), (341.0, 744.1), (64.3, 762.7)], (.58, .86), [([(.26, 1.02), (.34, .950), (1.02, .915), (1.02, 1.02)], (-.10, -.11))]), (2, [(339.0, 186.2), (626.8, 177.7), (628.9, 713.0), (359.5, 729.8)], (.58, .86), [(rect(.20, .74, .80, .805), (.0, .065)), (rect(.18, .875, .82, 1.02), (.03, -.15)), (rect(.12, .855, .44, .98), (.29, .0)), (rect(.80, .76, 1.02, 1.02), (-.30, .0))]),
                          (3, [(645.5, 175.8), (926.3, 170.4), (906.4, 710.9), (646.0, 724.8)], (.61, .86), [(rect(-.02, .76, .13, 1.02), (.22, .0)), (rect(-.02, .945, 1.02, 1.02), (.04, -.08))])):
        a = take("living-blossom-1-2-3", c, s, reach=6, edge=.002)
        for poly, shift in hide: a = heal(a, poly, shift, soft_edge=9)
        done(f"blossom-{k}", balance(a, "artwork/living-blossom-1-2-3", (300, 50, 700, 120), "#e0dedb", .74), s, roughness=.72)


def loft():
    s = (.48, .33); a = take("loft-mountains-water", [(179.9, 110.9), (816.6, 236.6), (847.4, 786.8), (157.5, 883.9)], s, reach=6, edge=.002); o = before("loft-mountains-water", a)
    done("loft-mountains-water", calm(a, o, 40, [rect(-.05, .42, .56, 1.05)], [rect(-.02, .60, .235, .84), rect(.19, .955, .52, 1.02)], 7), s, BOTH, roughness=.35)
    a = take("loft-palm-beach", [(134.2, 77.8), (777.2, 201.9), (795.7, 738.7), (110.1, 800.0)], s, reach=6, edge=.002); o = before("loft-palm-beach", a)
    done("loft-palm-beach", calm(a, o, 40, [rect(.36, .70, .82, .93), rect(.42, -.05, .53, .36), rect(.0, .52, .13, .80)], [rect(.025, .565, .108, .775)], 6), s, BOTH, roughness=.35)
    a = take("loft-tree-clouds", [(42.9, 48.7), (820.4, 238.0), (794.7, 846.6), (5.7, 944.3)], s, reach=6, edge=.002); o = before("loft-tree-clouds", a)
    done("loft-tree-clouds", calm(a, o, 40, [rect(.08, .48, .50, 1.05), rect(-.05, .05, .22, .5)], [rect(-.02, .10, .135, .80), rect(.25, .76, .48, 1.02)], 7), s, BOTH, roughness=.35)


# ---------------------------------------------------------------- upstairs

def primary_bath(): s = (.30, .30); a = take("primary-bath-pier", [(214.9, 311.0), (733.0, 308.0), (729.5, 693.1), (226.8, 694.4)], s, reach=6, edge=.0035); done("primary-bath-pier", balance(a, "artwork/primary-bath-pier", (300, 40, 800, 110), "#DDE2E5", .85), s, roughness=.55)


def primary_bedroom():
    s = (.805, .600); a = take("primary-pink-trees", [(274.0, 247.0), (808.2, 221.4), (797.7, 787.5), (272.4, 746.2)], s, reach=6, edge=.002); o = before("primary-pink-trees", a)
    a = calm(a, o, 60, [rect(.62, .55, 1.05, 1.05), rect(.28, .1, .46, .75), rect(.60, .30, .98, .6)], fast=7); done("primary-pink-trees", heal(a, rect(.850, .755, .965, .955), (-.150, .0), soft_edge=16), s, BOTH, roughness=.6)
    s = (.572, .860); a = take("primary-mountains", [(173.3, 69.1), (876.3, 58.0), (816.3, 841.9), (180.4, 807.1)], s, reach=0, edge=.006); o = before("primary-mountains", a)
    done("primary-mountains", calm(a, o, 60, [rect(.26, .33, .70, .66), rect(.70, .36, 1.05, .62)], [rect(.49, .372, .63, .40), rect(.49, .39, .55, .61)], fast=6), s, BOTH, roughness=.55)


def office():
    s = (1.187, .597); a = take("office-abstract", [(107.2, 252.5), (836.2, 299.9), (817.1, 773.5), (101.8, 750.0)], s, 1536, reach=6, edge=.0145); done("office-abstract", balance(a, "artwork/office-abstract", (300, 60, 700, 160), "#c8c493", .95), s, roughness=.7)
    s = (.203, .254); a = take("office-blossom", [(65.3, 148.2), (856.0, 160.6), (785.0, 805.3), (136.2, 803.1)], s, reach=6, edge=.0015); done("office-blossom", balance(a, "artwork/office-blossom", (200, 40, 700, 110), "#c8c493", .95), s, roughness=.7)
    s = (.51, .345); a = take("office-beach", [(185.2, 113.7), (836.6, -15.6), (842.3, 685.7), (191.7, 654.4)], s, reach=0, edge=.003)
    a = heal(a, [(.405, .70), (.46, .69), (.51, .80), (.50, .97), (.42, .97), (.41, .86)], (-.13, .003), soft_edge=7); a = heal(a, [(.685, .49), (.885, .49), (.885, .63), (.80, .655), (.685, .67)], (-.24, .0), soft_edge=9); o = before("office-beach", a)
    a = calm(a, o, 40, [rect(.30, .66, .70, 1.05), rect(.66, .42, 1.05, 1.05)], [[(.70, 1.02), (.77, .84), (.70, .68), (.79, .645), (.885, .63), (.90, .56), (.95, .40), (1.02, .30), (1.02, 1.02)]], 7); done("office-beach", a, s, BOTH, roughness=.35, note="the small figure is gone")


def office_moss():
    """Real moss in a deep frame. The photo becomes the skin of a relief, see assets/art-office-small-dark/build.py."""
    s = (.285, .285); a = take("office-small-dark-moss", [(267.5, 194.3), (746.5, 218.6), (724.2, 818.5), (272.9, 829.7)], s, frame=.010, reach=6); a = balance(a, "artwork/office-small-dark-moss", (450, 60, 700, 140), "#c8c493", .95); L = lin(a); y = L @ np.array([.3, .5, .2], np.float32); L = L * (np.clip(.055 / (blur(y, 30) + .01), .7, 1.5) ** .5)[..., None]; done("office-small-dark", v.encode(L), s, roughness=.9)


def office_garden():
    """The one picture with a person in it that the owner approved. Two windows shine in its glass at the upper edge. Behind them the sky and leaves come from a second photo of the same wall, in which nothing is mirrored. Nothing else is touched."""
    s = (.132, .1325); n = "people/frame-office-green-frame"; a = photo.flat(n, [(225.8, 364.1), (736.6, 360.1), (707.7, 701.3), (265.7, 709.7)], s, 4096, reach=0, edge=.0013); p.PPM = 4096; a = balance(a, n, (300, 60, 700, 160), "#d2cfb2", 1.22)
    b = photo.flat("photos/office-pegboard-wall", [(795.6, 569.7), (861.3, 569.7), (862.6, 662.1), (797.0, 662.1)], s, 4096, reach=0, edge=.0005); b = cv2.bilateralFilter(blur(b, 1.2), 7, .05, 4); h, w = a.shape[:2]
    G, O = (cv2.createCLAHE(3.0, (6, 6)).apply(cv2.cvtColor(v.to8(blur(x, 4)), cv2.COLOR_RGB2GRAY)) for x in (a, b)); M = np.eye(2, 3, dtype=np.float32); keep = (blur(a.min(2), 6) < .72).astype(np.uint8) * 255; _, M = cv2.findTransformECC(G, O, M, cv2.MOTION_AFFINE, (3, 400, 1e-7), keep, 9); b = cv2.warpAffine(b, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    A, B = lin(a), lin(b); m = blur(mask_of(a.shape, [[(-.02, -.02), (.106, -.02), (.100, .06), (.085, .115), (.055, .155), (-.02, .16)], [(.50, -.02), (.655, -.02), (.655, .15), (.632, .262), (.590, .258), (.575, .16), (.545, .10), (.52, .04)]]).astype(np.float32) / 255, 7); rim = ((m > .02) & (m < .5) | (cv2.dilate((m > .02).astype(np.uint8), np.ones((41, 41))) > 0) & (m <= .02)) & (A.min(2) < .6)
    B = B * (np.median(A[rim], 0) / np.maximum(np.median(B[rim], 0), 1e-4)); y = B @ np.array([.3, .5, .2], np.float32); B = B * np.clip(1 + 1.1 * (y - blur(y, 3)) / (y + .03), .6, 1.5)[..., None]; g = B @ np.array([.3, .5, .2], np.float32); B = np.maximum(g[..., None] + (B - g[..., None]) * 1.5, 0); out = A * (1 - m[..., None]) + p.soft(B) * m[..., None]
    done("office-green-frame", v.encode(out).astype(np.float32), s, ("the owner's photo, from two photos of it on the wall, cropped to the picture. The owner approved this one picture", MINE[1]), roughness=.5)


def garage_posters():
    s = (.203, .305)
    for k, c in ((1, [(109.0, 258.3), (293.1, 265.1), (289.3, 621.0), (104.1, 618.7)]), (2, [(743.6, 270.6), (918.4, 271.6), (917.3, 621.5), (741.2, 620.3)])):
        a = take("garage-dew-posters", c, s, reach=6, edge=.0015); done(f"garage-poster-{k}", tone(v.encode(lin(a) * .92), 1.0, .01, 1.04), s, roughness=.42)


def bedroom_a():
    """With the white edge of the mat, without the signature and number on it."""
    s = (.255, .173); a = take("bedroom-a-forest-panda", [(316.5, 373.6), (722.7, 348.1), (726.2, 717), (325.1, 719)], s, reach=0, edge=.002); a = tone(a, 1.0, .03, 1.05); e = round(.0095 * 2048); a = cv2.copyMakeBorder(a, e, e, e, e, cv2.BORDER_CONSTANT, value=[float(x) for x in rgb("#e2ddd0")])
    done("bedroom-a-forest", a, (.274, .192), roughness=.5, note="signature removed")


def bedroom_b_drawing():
    """The lines of the drawing on a clean board. The name under it is gone."""
    s = (.35, .338); a = photo.flat("artwork/bedroom-b-canvas-and-drawing", [(206.5, 167.7), (835.2, 168.5), (792.3, 643.7), (197.3, 624.9)], (.41, .41), 2400, reach=0, margin=.40); X, Y = .36 + 73.5 / 1200, .80 + 37.5 / 1200
    q = cv2.warpPerspective(a, cv2.getPerspectiveTransform(np.float32([[X, Y], [X + .350, Y], [X + .3515, Y + .3385], [X + .0055, Y + .3365]]) * 2400, np.float32([[0, 0], [717, 0], [717, 692], [0, 692]])), (717, 692), flags=cv2.INTER_AREA); p.PPM = 2048; g = q @ np.array([.3, .5, .2], np.float32)
    ground = cv2.dilate(blur(g, 1), np.ones((41, 41))); ground = np.minimum(blur(ground, 12), cv2.dilate(blur(g, 1), np.ones((25, 25)))); ink = np.clip((.80 - g / np.maximum(ground, .05)) / .28, 0, 1); ink[int(.69 * 692):] = 0; ink[:int(.05 * 692)] = 0; ink[:, :int(.10 * 717)] = 0; ink[:, int(.89 * 717):] = 0
    n, L, st, _ = cv2.connectedComponentsWithStats((ink > .3).astype(np.uint8)); keep = np.isin(L, [i for i in range(1, n) if st[i, 4] > 14]); ink = ink * cv2.dilate(keep.astype(np.uint8), np.ones((5, 5)))
    done("bedroom-b-drawing", rgb("#e6e5e1") * (1 - ink[..., None]) + rgb("#35322e") * ink[..., None], s, roughness=.5, note="handwriting removed")


def bedroom_b():
    n = "bedroom-b-posters-1-2-3"; s = (.28, .445); wall = (300, 180, 600, 250)
    for k, c in ((1, [(40.0, 362.5), (185.5, 369.7), (185.0, 655.0), (44.8, 652.9)]), (2, [(407.2, 378.9), (533.7, 381.9), (528.0, 659.4), (405.8, 658.6)]), (3, [(753.2, 386.5), (890.2, 392.2), (874.3, 670.3), (740.8, 666.6)])):
        a = take(n, c, s, reach=6, edge=.002)
        done(f"bedroom-b-poster-{k}", balance(a, "artwork/" + n, (412, 642, 428, 654) if k == 2 else wall, "#dfdeda" if k == 2 else "#c6c4c1", 1.0), s, roughness=.45)
    n = "bedroom-b-posters-4-5-6"; wall = (420, 60, 640, 180)
    for k, c, s, f in ((4, [(26.7, 287.4), (359.5, 294.2), (371.4, 891.3), (81.8, 880.1)], (.584, .884), .013), (5, [(400.6, 404.6), (652.2, 409.6), (634.6, 821.6), (402.6, 815.9)], (.424, .584), .013), (6, [(681.2, 241.1), (939.4, 246.9), (897.9, 680.1), (660.5, 674.0)], (.45, .61), 0)):
        a = take(n, c, s, frame=f, reach=6, edge=0 if f else .002); done(f"bedroom-b-poster-{k}", balance(a, "artwork/" + n, wall, "#c6c4c1", 1.0), s, roughness=.45)
    s = (.41, .41); a = take("bedroom-b-canvas-and-drawing", [(206.5, 167.7), (835.2, 168.5), (792.3, 643.7), (197.3, 624.9)], s, reach=6, edge=.002); done("bedroom-b-canvas", balance(a, "artwork/bedroom-b-canvas-and-drawing", (250, 40, 600, 130), "#c6c4c1", 1.0), s, roughness=.7)


def craft_room():
    """The kids' pictures on the front wall. Only the painted part of each: the labels above two of them carry names."""
    n = "family-room-front-wall"; wall = (632, 237, 654, 313); q = lambda *P: [(x / 1.4, y / 1.054) for x, y in P]                 # corners as seen in a copy 1400 wide
    for aid, s, c in (("family-kids-5", (.28, .21), q((968.5, 508), (1101.5, 507), (1099, 605.5), (967.5, 606.5))),
                      ("family-kids-7", (.21, .205), q((438.5, 469), (535, 473.5), (532, 570), (437, 565))),
                      ("family-kids-8", (.145, .205), q((933, 242.5), (997.5, 243.5), (995, 341), (933, 336))),
                      ("family-kids-9", (.305, .225), q((728, 213), (869, 212.5), (869, 316), (728, 320))),
                      ("family-kids-10", (.31, .225), q((549, 452.5), (686.5, 457.5), (683, 559), (545, 553))),
                      ("family-kids-11", (.215, .23), q((221, 410), (320, 409), (321, 516.5), (221, 516)))):
        a = take(n, c, s, ppm=1536, reach=0, edge=.002); done(aid, tone(balance(a, "artwork/" + n, wall, "#edebe6", .96), 1.0, .0, 1.05), s, roughness=.85)


JOBS = (foyer_lighthouse, dining_blossom, dining_geometric, dining_map, kitchen_sunflowers, nook_botanicals, half_bath, living_blossom, loft, primary_bath, primary_bedroom, office, office_moss, office_garden, garage_posters, bedroom_a, bedroom_b, bedroom_b_drawing, craft_room)

if __name__ == "__main__":
    for job in JOBS:
        if not sys.argv[1:] or job.__name__ in sys.argv[1:]: print(job.__name__, flush=True); job()
