"""Writes asset.json and build.py of the rec room's pieces that reckit.py makes. Sizes come from the last build (build/assets/<id>/size.json) when there is one."""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/"
hinge = lambda o, travel: {"object": o, "type": "hinge", "axis": [0, 0, 1], "travel": travel, "default": 0}
seat = lambda x, y, z, stand, eye=1.16: {"position": [x, y, z], "facing": 0, "eye": eye, "stand": stand}
shelf = lambda n, z, a, b, clear, behind=None, on=None: {k: v for k, v in dict(name=n, z=z, min=a, max=b, clear=clear, behind=behind, on=on).items() if v is not None}
def fr(w, d, h, split, say):
    x = w / 2 - .055; lo = .075; hi = (split or h) - .045; zs = [lo + (hi - lo) * q for q in ((.36, .68) if hi - lo > .5 else (.5,))]; y = (-d / 2 + .115, d / 2 - .085); s = [shelf("floor", lo + .002, [-x, y[0]], [x, y[1]], .16, say)] + [shelf(f"shelf-{i + 1}", round(z + .003, 4), [-x, y[0]], [x, y[1]], .16, say) for i, z in enumerate(zs)]
    return s + ([shelf("freezer", split + .032, [-x, y[0]], [x, y[1]], .14, say + " freezer")] if split else [])
# id: (name, call, size, triangles, extra)
P = {
 "bar-cabinet": ("Rustic pine bar cabinet with a steel sink and a black gooseneck tap", "bar_cabinet()", (1.06, .5, 1.23), 26000, {"moving": [hinge("door-1", -100), hinge("door-2", 100), hinge("door-3", 100), {"object": "lever-left", "type": "hinge", "axis": [0, 0, 1], "travel": 60, "default": 0}, {"object": "lever-right", "type": "hinge", "axis": [0, 0, 1], "travel": -60, "default": 0}], "opens": [{"say": "cabinet", "parts": [f"door-{i}"]} for i in (1, 2, 3)], "shelves": [shelf("left-low", .088, [-.44, -.16], [-.18, .2], .25, "cabinet"), shelf("mid-low", .088, [-.14, -.16], [.14, .2], .25, "cabinet"), shelf("right-low", .088, [.18, -.16], [.46, .2], .25, "cabinet"), shelf("left", .373, [-.44, -.13], [-.18, .2], .25, "cabinet"), shelf("mid", .373, [-.14, -.13], [.14, .2], .25, "cabinet"), shelf("right", .373, [.18, -.13], [.46, .2], .25, "cabinet")]}),
 "bar-cart": ("Narrow pine cart with a black tray and two wine racks", "bar_cart()", (.36, .4, .82), 12000, {}),
 "fridge-tall": ("Small fridge with a freezer on top, steel doors", "fridge(.48, .50, 1.18, .82)", (.48, .505, 1.18), 16000, {"moving": [hinge("door", -105), hinge("freezer-door", -105)], "opens": [{"say": "bar fridge", "parts": ["door"]}, {"say": "bar fridge freezer", "parts": ["freezer-door"]}], "shelves": fr(.48, .5, 1.18, .82, "bar fridge")}),
 "fridge-low": ("Small fridge with one steel door", "fridge(.47, .50, .84)", (.47, .505, .84), 12000, {"moving": [hinge("door", -105)], "opens": [{"say": "small fridge", "parts": ["door"]}], "shelves": fr(.47, .5, .84, None, "small fridge")}),
 "barrel": ("Oak wine barrel with zinc hoops", "barrel()", (.69, .69, .89), 16000, {}),
 "rocker": ("Red brown rocking chair with slats and a woven rush seat", "rocker()", (.63, .85, 1.1), 14000, {"seats": [seat(0, -.05, .43, [0, -.75])]}),
 "game-table": ("Game table under a brown vinyl cover, balls in their racks", "pool_table()", (2.2, 1.16, .815), 24000, {}),
 "bookcase": ("Low cherry bookcase with two shelves", "bookcase()", (.66, .27, .78), 2000, {"shelves": [shelf("low", .118, [-.3, -.12], [.3, .11], .30), shelf("high", .458, [-.3, -.12], [.3, .11], .5)]}),
 "console": ("Cherry TV console with two low drawers", "mission(1.25, .42, .76, 2)", (1.25, .42, .76), 5000, {}),
 "end-table": ("Cherry end table with a low drawer", "mission(.55, .55, .60, 1)", (.55, .55, .6), 4000, {}),
 "corner-shelf": ("Tall black corner shelf, scalloped frame, pine back", "corner_shelf()", (.56, .56, 1.92), 9000, {"shelves": [shelf(f"s{i + 1}", round(z + .02, 3), [0, 0], [.24, .24], c) for i, (z, c) in enumerate(((.10, .33), (.47, .31), (.82, .30), (1.16, .30), (1.50, .34), (1.88, .3)))]}),
 "sled": ("Old wooden sled with iron runners, leaning", "sled()", (.48, .3, 1.18), 6000, {}),
 "pedestal-table": ("Round dark pedestal table on four scrolled feet", "pedestal()", (.68, .68, .70), 12000, {}),
 "brass-lamp": ("Turned brass table lamp with a white shade", "brass_lamp()", (.38, .38, .785), 9000, {}),
 "student-lamp": ("Brass lamp with two arms and an oval tan shade", "student_lamp()", (.44, .245, .572), 10000, {}),
 "stove": ("Little black electric stove", "stove()", (.52, .34, .58), 5000, {}),
 "lantern": ("Small lantern of gray wood and zinc", "lantern()", (.14, .14, .32), 5000, {"loose": True}),
 "kettle": ("Black iron kettle", "kettle()", (.25, .19, .22), 5000, {"loose": True}),
 "news-stand": ("Folding wooden stand with an old newspaper", "news_stand()", (.45, .45, .92), 4000, {}),
 "globe": ("Small globe of thin plywood", "globe()", (.23, .15, .32), 12000, {"loose": True}),
 "ferris-wheel": ("Ferris wheel model of thin plywood", "ferris()", (.162, .036, .193), 7000, {"loose": True}),
 "tram-model": ("Tram model of thin plywood", "tram()", (.25, .07, .13), 3000, {"loose": True}),
 "bottle-big": ("Big green bottle with a plain label", "bottle(.062, .40, 'glass-bottle-green')", (.125, .125, .4), 5000, {"loose": True}),
 "growler": ("Dark glass jug with a handle", "growler()", (.12, .13, .247), 5000, {"loose": True}),
 "weight-rack": ("Black rack with three rows of dumbbells", "weight_rack()", (.76, .46, .9), 15000, {}),
 "weight-bench": ("Folding black weight bench, laid flat", "weight_bench()", (.48, 1.15, .46), 9000, {}),
 "pendant": ("Square zinc lantern on a chain", "pendant()", (.2, .2, .46), 9000, {"origin": "ceiling"}),
 "recliner": ("Wide recliner in taupe suede cloth", "recliner()", (.95, 1.0, 1.05), 26000, {"seats": [seat(0, -.14, .47, [0, -.85])]}),
 "ottoman": ("Tufted ottoman in cream linen on black feet", "ottoman()", (1.12, .68, .46), 14000, {}),
 "rug-red": ("Red rug with cream scrolls, 2.3 by 1.6 m", "rug()", (2.3, 1.6, .01), 4000, {}),
 "loveseat": ("Tan chenille loveseat with rolled arms", "sofa('loveseat')", (1.8, .945, .89), 23000, {"seats": [seat(-.37, -.16, .45, [-.37, -.8]), seat(.37, -.16, .45, [.37, -.8])]}),
 "sofa-tan": ("Tan chenille sofa with two wide cushions", "sofa('wall')", (2.06, .95, .87), 25000, {"seats": [seat(-.42, -.14, .45, [-.42, -.82]), seat(.42, -.14, .45, [.42, -.82])]}),
 "throw-navy": ("Navy and red fleece over the back of the loveseat", "throw('loveseat', .28, .95, 'fabric-fleece-navy-red', (66, -150), 3)", (.95, .4, .5), 8000, {"loose": True}),
 "throw-slate": ("Slate plush throw over the back of the wall sofa", "throw('wall', -.1, 1.25, 'fabric-plush-slate', (64, -80), 5)", (1.25, .4, .4), 8000, {"loose": True}),
 "tv": ("Black 55 inch TV with a silver bar below, screen off", "tv()", (1.23, .06, .76), 4000, {"origin": "custom", "about": "Origin: middle of the lower edge of the back, on the wall", "picture": {"object": "screen", "size": [1.2096, .6804]}}),
 "clock": ("Round pewter wall clock", "clock()", (.281, .032, .281), 12000, {"origin": "wall", "moving": [{"object": "hand-" + h, "type": "spin", "axis": [0, 1, 0], "travel": 360, "default": 0} for h in ("hour", "minute", "second")]}),
 "pillow-leaf": ("Cream pillow with tan and sage leaves", "soft.pillow('pillow', .47, 'fabric-leaf-print', 3900, stuffing=5.8, seed=17, piping=.004, print_size=.5)", (.47, .47, .17), 4200, {"loose": True}),
}
G, K, RED = "metal-gold-antique", "paint-black-wood", "wood-cherry-rubbed"; fr_ = lambda a, w, h, width, mat, **k: f"framed('rec-room-{a}', ({w}, {h}), {width}, mat='{mat}', glass=True" + "".join(f", {q}={v!r}" for q, v in k.items()) + ")"
gold = lambda w: [(0, 0), (0, .020, .003), (w * .3, .034, .005), (w * .55, .024, .004), (w * .8, .028, .003), (w, .018, .002), (w, .012)]
ART = {
 "rail-map": ("Railroad map of the states in a black frame", 1.46, 1.02, .022, K, {}), "battle-map": ("Old map of battlefields in a black frame", .60, .78, .026, K, {}), "constitution": ("Old parchment with the opening of the Constitution", .68, .83, .032, K, {}),
 "panorama": ("Bird's eye view of a battlefield in a gold frame", 1.08, .76, .052, G, dict(profile=gold(.052), depth=.017)), "gates": ("Old photograph of a fair in a gold frame, black mat", .66, .54, .032, G, dict(board="paper-cover-black", opening=(.50, .37), profile=gold(.032), depth=.017)),
 "city": ("Long old photograph of a city in a red brown frame", 1.16, .46, .075, RED, dict(profile=[(0, 0), (0, .016, .003), (.040, .032, .010), (.070, .020, .003), (.075, .014)], depth=.018)), "canal": ("Colored old postcard of a canal", .42, .33, .028, "wood-cherry-dark", {}), "street": ("Old photograph of a street, dark mat, gold frame", .66, .54, .034, G, dict(board="paint-3a2624", opening=(.44, .31), profile=gold(.034), depth=.017)),
 "tavern": ("Print of men in red coats at a tavern table", .56, .46, .042, K, dict(board="paint-e6d9c6", opening=(.36, .26), profile=[(0, 0), (0, .024, .003), (.014, .026, .004), (.020, .018, .002), (.034, .020, .003), (.042, .014, .001), (.042, .012)], depth=.017)), "harbor": ("Print of a harbor in blue", .50, .39, .024, "wood-cherry-dark", dict(board="paint-e2d3c0", opening=(.36, .23))), "ships": ("Drawing of ships, black frame", .30, .26, .018, K, {}), "tower": ("Old photograph of a tower, white mat", .48, .57, .028, "wood-cherry-dark", dict(board="paint-efeee9", opening=(.25, .33))),
 "flags": ("Flags of two centuries in a long black frame", .68, .206, .026, K, {}), "coins": ("Old coins and stamps, black frame", .34, .44, .026, K, {}), "valley": ("Black and white valley, black frame, white mat", .50, .39, .022, K, dict(board="paint-efeee9", opening=(.34, .23))), "shore": ("Small seaside picture in a red frame", .22, .17, .026, "wood-russet-varnished", {}), "hill": ("Small mountain picture in a dark frame", .24, .19, .020, K, {}),
}
SIGN = {"horse": ("Small painted inn sign with a horse", .24, .34, "(.19, .235, 'wood-antique-dark', 'metal-gold-antique', .24, .34)"), "eagle": ("Painted inn sign with an eagle", .29, .46, "(.22, .32, 'paint-3a2b28', 'paint-6b2a26', .29, .46)")}
guess = {"fridge-tall": "handles and inside", "game-table": "everything under the cover except the ends", "globe": "coast lines, simplified"}
only = sys.argv[1:]
for k, (name, call, size, tris, extra) in P.items():
    if only and k not in only: continue
    i = "rec-room-" + k; d = R + f"assets/{i}/"; os.makedirs(d, exist_ok=True); s = R + f"build/agents/rec-room/size-{k}.json"
    if os.path.exists(s): size = json.load(open(s))
    j = {"id": i, "name": name, "size": [round(v, 3) for v in size], "source": "build.py", "license": "made for this project", "budget": {"triangles": tris}, "origin": "floor", "status": "done", "size_tolerance": .02, "seen": ["video-basement 175 to 275"], "estimated": [guess.get(k, "back, underside, exact size")], "moving": [], **extra}
    open(d + "asset.json", "w").write(json.dumps(j, indent=1) + "\n")
    open(d + "build.py", "w").write(f'"""{name}. The shape is in assets/rec-room-kit/reckit.py."""\nimport importlib.util\nfrom bl.common import *\n\nspec = importlib.util.spec_from_file_location("reckit", ROOT / "assets/rec-room-kit/reckit.py"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)\n\n\ndef build(): kit.{call}\n')
KIT = 'spec = importlib.util.spec_from_file_location("%s", ROOT / "assets/%s"); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)'
def art(k, name, w, h, call, kit, deep):
    i = "art-rec-room-" + k; d = R + f"assets/{i}/"; os.makedirs(d, exist_ok=True)
    json.dump({"id": i, "name": name, "size": [w, deep, h], "source": "build.py", "license": "made for this project", "budget": {"triangles": 1500}, "origin": "wall", "status": "done", "size_tolerance": .02, "seen": ["video-basement 178 to 270"], "estimated": ["size, depth of the frame"], "moving": []}, open(d + "asset.json", "w"), indent=1)
    open(d + "build.py", "w").write(f'"""{name}."""\nimport importlib.util\nfrom bl.common import *\n\n{KIT % (("kit", "art-kit/kit.py") if kit else ("reckit", "rec-room-kit/reckit.py"))}\n\n\ndef build(): kit.{call}\n')
if not only:
    for k, (name, w, h, width, mat, more) in ART.items(): art(k, name, w, h, fr_(k, w, h, width, mat, **more), True, .034 if mat == G else .032 if k == "city" else .026 if k == "tavern" else .018)
    for k, (name, w, h, a) in SIGN.items(): art(k, name, w, h, f"inn_sign('rec-room-{k}', {a[1:]}", False, .026)
    art("welcome", "Gray plank that says welcome", .42, .15, "welcome()", False, .0184)
