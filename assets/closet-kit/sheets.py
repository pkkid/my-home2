#!/usr/bin/env python3
"""Draws the printed sheets of the closets and the pantry as SVG: board games, cereal boxes, small labels. All names and designs are made up.
    python3 assets/closet-kit/sheets.py && for s in "label-board-games 2048" "label-pantry-boxes 2048" "label-pantry-small 2048"; do assets/closet-kit/sheet.sh $s; done"""
import json, math, pathlib, random
ROOT = pathlib.Path(__file__).resolve().parents[2]; R = random.Random(5); N = [0]


def T(x, y, s, size, fill="#fff", font="Montserrat", weight=800, anchor="middle", spacing=0, extra=""): return f'<text x="{x}" y="{y}" font-family="{font}" font-weight="{weight}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" letter-spacing="{spacing}" {extra}>{s}</text>'
def at(x, y, w, h, body, turn=""): N[0] += 1; return f'<g transform="translate({x} {y}) {turn}"><clipPath id="c{N[0]}"><rect width="{w}" height="{h}"/></clipPath><g clip-path="url(#c{N[0]})">{body}</g></g>'
def rect(x, y, w, h, f, r=0, extra=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" {extra}/>'
def circ(x, y, r, f, extra=""): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" {extra}/>'
def path(d, f, extra=""): return f'<path d="{d}" fill="{f}" {extra}/>'
def grad(id, a, b, x2=0, y2=1): return f'<linearGradient id="{id}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
def rad(id, a, b, c=None): return f'<radialGradient id="{id}" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="{a}"/><stop offset="{0.6 if c else 1}" stop-color="{b}"/>{f"""<stop offset="1" stop-color="{c}"/>""" if c else ""}</radialGradient>'
def sheet(id, mm, body, defs, px, rough, about):
    d = ROOT / "materials" / id; d.mkdir(exist_ok=True); (d / "sheet.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 {mm} {mm}"><defs>{defs}</defs><rect width="{mm}" height="{mm}" fill="#e6e2d8"/>\n{body}\n</svg>\n')
    (d / "material.json").write_text(json.dumps({"id": id, "about": about, "source": "made for this project (assets/closet-kit/sheets.py)", "license": "Original work", "color": "#ffffff", "roughness": rough, "size_m": [mm / 1000, mm / 1000], "texels_per_m": round(px / mm * 1000), "files": {"color": "color.jpg"}}, indent=2) + "\n")


# ---------------------------------------------------------------- board games

def pine(x, y, h, f): return "".join(path(f"M{x} {y - h * (1 - k * 0.24)}l{h * (0.14 + 0.07 * k)} {h * 0.42}h{-h * (0.28 + 0.14 * k)}z", f) for k in range(3)) + rect(x - h * 0.03, y - h * 0.12, h * 0.06, h * 0.12, "#3a2a1c")
def games():
    A = rect(0, 0, 304, 304, "url(#dawn)") + circ(208, 104, 34, "#f8d98a") + path("M0 190L62 118l34 40 48-66 62 84 40-46 58 66v120H0z", "#6e9a94") + path("M144 92l20 28-12-4-10 12-12-10-10 6z", "#eef2ec") + path("M0 214q60-46 120-14t184-22v130H0z", "#3f6f62") + path("M0 246q90-40 170-6t134-18v90H0z", "#2f4a3c")
    A += path("M150 304q-34-34 6-52t10-34q-14-10 6-22", "none", 'stroke="#ecd9a8" stroke-width="7" stroke-dasharray="11 7" stroke-linecap="round"')
    for x, y, h, c in ((28, 270, 66, "#1f362c"), (62, 284, 52, "#264236"), (252, 276, 74, "#1f362c"), (282, 292, 56, "#264236"), (222, 290, 46, "#2b4c3d"), (96, 262, 34, "#2b4c3d")): A += pine(x, y, h, c)
    A += path("M176 250l16-28 16 28z", "#d9713c") + path("M192 222l5 28h-10z", "#f3e4bd") + T(152, 46, "PINE RIDGE", 34, "#24392f", "Poppins", 700, spacing=1) + T(152, 71, "TRAIL", 24, "#a9471f", "Poppins", 700, spacing=9) + T(152, 294, "A hiking game for 2 to 5 players", 9.5, "#ecd9a8", weight=600)
    a = rect(0, 0, 304, 70, "#2f4a3c") + path("M0 70q60-26 120-10t184-14v24z", "#3f6f62") + pine(24, 60, 42, "#1f362c") + pine(278, 60, 46, "#1f362c") + T(152, 34, "PINE RIDGE TRAIL", 19, "#f3e4bd", "Poppins", 700, spacing=1.5) + T(152, 52, "2 to 5 players, 45 minutes", 8, "#d8c793", weight=600)
    B = rect(0, 0, 299, 299, "url(#dusk)") + "".join(circ(R.uniform(5, 294), R.uniform(5, 120), R.uniform(0.6, 1.5), "#f6e8c2") for _ in range(46)) + circ(66, 62, 22, "#f4e6bd") + circ(75, 56, 20, "#253a63")
    B += path("M0 176h40v-30h18v-14l12-10 12 10v14h22v-22h30v40h26v-52h9l7-16 7 16h9v62h30v-28h36v18h31v40H0z", "#1b2b4a") + "".join(rect(x, y, 5, 7, "#f5c55f") for x, y in ((46, 154), (66, 140), (86, 156), (110, 134), (120, 134), (110, 148), (228, 156), (240, 156), (262, 166)))
    B += path("M165 116h16l56-20v52z", "#f8dd91", 'opacity=".38"') + rect(166, 108, 14, 10, "#fbe6a4") + rect(0, 176, 299, 123, "#1f4a68") + "".join(path(f"M{R.uniform(-10, 270)} {y}q12-5 24 0t24 0", "none", f'stroke="{c}" stroke-width="2" stroke-linecap="round"') for y in range(186, 296, 9) for c in ("#3e7d96", "#2f6680"))
    for x, y, s, c in ((82, 236, 1.0, "#c9482f"), (206, 262, 1.3, "#e2a63d")): B += f'<g transform="translate({x} {y}) scale({s})">' + path("M-34 0h68q-6 18-20 18h-30q-14 0-18-18z", c) + rect(-1.5, -50, 3, 50, "#ecdcb8") + path("M4-46q26 18 22 40H4z", "#f4ead0") + path("M-4-40q-20 16-20 34h20z", "#e6d6b0") + circ(-20, -6, 4.5, "#f9cf66") + "</g>"
    B += T(150, 34, "LANTERN", 33, "#f8e6b4", "Libertinus Serif Display", 700, spacing=5) + T(150, 62, "HARBOR", 27, "#f0b552", "Libertinus Serif Display", 700, spacing=8) + T(150, 291, "Bring every boat home before dark", 9.5, "#f4ead0", weight=600)
    b = rect(0, 0, 299, 60, "#23405e") + "".join(path(f"M{x} 52q8-4 16 0t16 0", "none", 'stroke="#3e7d96" stroke-width="2"') for x in range(-4, 300, 34)) + T(150, 31, "LANTERN HARBOR", 18, "#f8e6b4", "Libertinus Serif Display", 700, spacing=3) + T(150, 44, "2 to 4 players, 30 minutes", 7.5, "#cfe0e4", weight=600) + circ(26, 26, 6, "#f9cf66") + circ(273, 26, 6, "#f9cf66")
    C = rect(0, 0, 272, 204, "#c8743a"); pal = ["#f2e3c4", "#2e6f73", "#e9b44c", "#8f2f2a", "#3b4a6b"]
    for i in range(12):
        for j in range(9):
            if 2 <= j <= 5 and 1 <= i <= 10: continue
            x, y, c, e = i * 22.67, j * 22.67, pal[(i * 3 + j * 2 + i * j) % 5], pal[(i + j * 3 + 1) % 5]; k = (i * 7 + j * 5) % 4; C += rect(x + 0.8, y + 0.8, 21, 21, c, 2) + (circ(x + 11.3, y + 11.3, 6, e) if k == 0 else path(f"M{x + 1} {y + 21.6}v-20.6h20.6z", e) if k == 1 else path(f"M{x + 11.3} {y + 3}l8 8.3-8 8.3-8-8.3z", e) if k == 2 else rect(x + 6, y + 6, 10.6, 10.6, e))
    C += rect(24, 47, 224, 88, "#f2e3c4", 3) + T(136, 90, "Tumble", 40, "#8f2f2a", "Poppins", 700) + T(136, 124, "TILES", 27, "#2e6f73", "Poppins", 700, spacing=12); tiles = rect(0, 0, 272, 48, "#c8743a") + "".join(rect(4 + i * 12, 34, 9, 9, pal[i % 5], 1) for i in range(23)) + T(136, 26, "TUMBLE TILES", 17, "#f2e3c4", "Poppins", 700, spacing=2)
    D = rect(0, 0, 204, 149, "#43355c") + circ(172, 48, 20, "#f1dfae") + "".join(circ(R.uniform(3, 200), R.uniform(3, 90), R.uniform(0.5, 1.2), "#f1dfae") for _ in range(30)) + path("M0 112q60-10 204 2v10q-120-10-204-2z", "#2a2039")
    for x, s, c in ((58, 1.0, "#c98a4b"), (98, 0.78, "#8fa3b8"), (132, 0.9, "#b9654e")): D += f'<g transform="translate({x} 113) scale({s})">' + path("M-19-8q-3-34 4-44l8 6h14l8-6q7 10 4 44q-6 10-19 10t-19-10z", c) + path("M-10-6q0-20 10-20t10 20q-4 6-10 6t-10-6z", "#f1dfae") + "".join(path(f"M{e - 6}-34q6 6 12 0", "none", 'stroke="#2a2039" stroke-width="2.4" stroke-linecap="round"') for e in (-8, 8)) + path("M-3-30h6l-3 6z", "#e9b44c") + "</g>"
    D += T(74, 28, "Sleepy Owls", 19, "#f1dfae", "Poppins", 700) + T(74, 41, "A quiet card game", 7.5, "#cbbce0", weight=600); d = rect(0, 0, 204, 42, "#43355c") + T(102, 25, "Sleepy Owls", 16, "#f1dfae", "Poppins", 700) + circ(22, 19, 8, "#f1dfae") + circ(25, 17, 7, "#43355c")
    sheet("label-board-games", 800, at(0, 0, 306, 306, A) + at(320, 0, 301, 301, B) + at(0, 320, 274, 206, C) + at(320, 320, 206, 151, D) + at(0, 540, 306, 72, a) + at(320, 540, 301, 62, b) + at(0, 625, 274, 50, tiles) + at(320, 625, 206, 44, d), grad("dawn", "#f6d9a2", "#eaa477") + grad("dusk", "#1c2c50", "#a45c5a"), 2048, 0.42, "Covers and sides of four original board games. Each has its own place")


# ---------------------------------------------------------------- cereal

def bowl(x, y, w, c): return f'<ellipse cx="{x}" cy="{y + w * 0.36}" rx="{w * 0.40}" ry="{w * 0.05}" fill="#000" opacity=".16"/>' + path(f"M{x - w / 2} {y}q{w * 0.06} {w * 0.36} {w * 0.30} {w * 0.36}h{w * 0.40}q{w * 0.24} 0 {w * 0.30} {-w * 0.36}z", f"url(#{c})") + f'<ellipse cx="{x}" cy="{y}" rx="{w / 2}" ry="{w * 0.13}" fill="#f7f5ef"/><ellipse cx="{x}" cy="{y}" rx="{w * 0.46}" ry="{w * 0.110}" fill="#fbf7ea"/>'
def heap(x, y, w, n, draw, up=0.20):
    out = []; q = []
    for _ in range(n): a, r = R.uniform(0, 6.283), math.sqrt(R.random()); q.append((x + math.cos(a) * r * w * 0.42, y + math.sin(a) * r * w * 0.085 - (1 - r * r) * w * up * R.uniform(0.75, 1)))
    for a, b in sorted(q, key=lambda p: p[1] + 0.3 * abs(p[0] - x) * -0): out.append(draw(a, b))
    return "".join(out)
def loop(a, b, s=6.4): t = R.uniform(0, 180); return f'<g transform="translate({a:.1f} {b:.1f}) rotate({t:.0f}) scale(1 {R.uniform(.5, .95):.2f})"><circle r="{s}" fill="none" stroke="#a8661d" stroke-width="{s * .86:.1f}"/><circle r="{s}" cy="-.7" fill="none" stroke="#e2a23c" stroke-width="{s * .66:.1f}"/><circle r="{s * 1.02}" cx="-.5" cy="-1.2" fill="none" stroke="#f4cd77" stroke-width="{s * .2:.1f}"/></g>'
def flake(a, b): t = R.uniform(0, 360); s = R.uniform(.8, 1.3); c, d = R.choice((("#c98436", "#e9b264"), ("#b9722c", "#dc9f4e"), ("#d6974a", "#f2c47e"))); return f'<g transform="translate({a:.1f} {b:.1f}) rotate({t:.0f}) scale({s:.2f} {s * R.uniform(.5, .9):.2f})">' + path("M-9 1q-1-7 5-7t8-1 5 6-4 7-9 1-5-6z", c) + path("M-7 0q0-5 4-5t6-1 4 5-3 4-7 1-4-4z", d) + "</g>"
def berry(a, b): r = R.uniform(4.6, 6.4); return circ(f"{a:.1f}", f"{b:.1f}", f"{r:.1f}", "url(#blue)") + path(f"M{a - 1.6:.1f} {b - 1.5:.1f}l1.6-1 1.6 1-.6 1.8h-2z", "#1d2547")
def straw(a, b): return f'<g transform="translate({a:.1f} {b:.1f}) rotate({R.uniform(-60, 60):.0f})">' + path("M0 9q-9-6-8-12t8-5 8 5-8 12z", "url(#red)") + "".join(circ(x, y, .55, "#f7dc9a") for x, y in ((-3, -3), (0, -4.5), (3, -3), (-2, 1), (2, 1), (0, 4))) + path("M-5-8q5 3 10 0l-3-3h-4z", "#4f8a3c") + "</g>"
def cluster(a, b): return "".join(f'<ellipse cx="{a + R.uniform(-4, 4):.1f}" cy="{b + R.uniform(-3, 3):.1f}" rx="3.4" ry="2.1" transform="rotate({R.uniform(0, 180):.0f} {a:.1f} {b:.1f})" fill="{R.choice(("#d9a45c", "#c48a42", "#ecc78a", "#b0762f"))}"/>' for _ in range(9))
def almond(a, b): return f'<g transform="translate({a:.1f} {b:.1f}) rotate({R.uniform(0, 180):.0f})">' + path("M-8 0q4-6 10-4t6 4-6 4-10-4z", "#8e5527") + path("M-6-.4q4-4 9-2.6", "none", 'stroke="#c58a50" stroke-width="1"') + "</g>"
def moon(a, b): return f'<g transform="translate({a:.1f} {b:.1f}) rotate({R.uniform(0, 360):.0f})">' + path("M-2-8a8 8 0 1 0 8 11a6.6 6.6 0 0 1-8-11z", R.choice(("#4a2a1a", "#5d3622", "#3c2116"))) + path("M-3-6a6 6 0 0 0-1 9", "none", 'stroke="#8b5a3c" stroke-width="1.1" stroke-linecap="round"') + "</g>"


def facts(x, y, w, h, ink="#222"):
    out = rect(x, y, w, h, "#fbfaf5") + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{ink}" stroke-width=".7"/>' + T(x + w / 2, y + 7, "Nutrition Facts", 4.6, ink) + rect(x + 2, y + 9.2, w - 4, 1.5, ink)
    for k, (a, b) in enumerate((("Calories", "140"), ("Total fat", "2 g"), ("Sodium", "150 mg"), ("Total carbs", "29 g"), ("Fiber", "4 g"), ("Sugars", "7 g"), ("Protein", "4 g"), ("Iron", "20%"), ("Calcium", "10%"))):
        yy = y + 17 + k * (h - 20) / 9; out += T(x + 3, yy, a, 3.8, ink, weight=600, anchor="start") + T(x + w - 3, yy, b, 3.8, ink, weight=700, anchor="end") + rect(x + 2, yy + 1.5, w - 4, .25, ink)
    return out


def boxes():
    def box(x, y, bg, side, top, ink, lines, art, net, accent, words):
        F = rect(0, 0, 190, 280, bg) + art + "".join(T(95, yy, s, z, c, f, w, spacing=sp) for s, yy, z, c, f, w, sp in lines) + T(12, 271, net, 6.2, ink, weight=700, anchor="start"); S = rect(0, 0, 60, 280, side) + f'<g transform="translate(36 128) rotate(-90)">' + T(0, 0, words, 17 if len(words) < 14 else 13.5, accent, "Poppins", 700) + "</g>" + facts(7, 190, 46, 78) + rect(0, 0, 60, 8, accent, extra='opacity=".85"'); return at(x, y, 190, 280, F) + at(x + 190, y, 60, 280, S)
    sun = "".join(path(f"M95 176L{95 + 260 * math.cos(a):.0f} {176 + 260 * math.sin(a):.0f}L{95 + 260 * math.cos(a + .14):.0f} {176 + 260 * math.sin(a + .14):.0f}z", "#f7c64a") for a in (k * .2805 for k in range(23)))
    a1 = sun + circ(95, 172, 74, "#fbe3a0") + bowl(95, 196, 148, "bB") + heap(95, 196, 148, 74, loop) + path("M0 0h190v84q-95 34-190 0z", "#b4372a") + path("M0 84q95 34 190 0v5q-95 34-190 0z", "#fbf1d6")
    a2 = rect(0, 0, 190, 280, "url(#mint)") + circ(150, 48, 90, "#ffffff", 'opacity=".22"') + bowl(95, 206, 150, "bW") + heap(95, 206, 150, 46, flake, .16) + "".join((straw if k % 2 else berry)(95 + 44 * math.cos(k * 1.05), 190 + 8 * math.sin(k * 1.05) - 8) for k in range(6)) + "".join(berry(R.uniform(12, 178), R.uniform(246, 256)) for _ in range(5)) + "".join(straw(x, y) for x, y in ((24, 238), (166, 236), (150, 252)))
    a3 = rect(0, 0, 190, 280, "#efe4cd") + path("M0 150q95-30 190 0v130H0z", "#8c6a43") + rect(20, 20, 150, 92, "#26443c", 4) + f'<rect x="24" y="24" width="142" height="84" rx="2" fill="none" stroke="#d9b572" stroke-width="1.2"/>' + bowl(95, 196, 146, "bG") + heap(95, 196, 146, 40, cluster, .18) + "".join(almond(95 + R.uniform(-42, 42), 186 + R.uniform(-14, 6)) for _ in range(9)) + "".join(almond(x, y) for x, y in ((26, 246), (44, 256), (160, 250), (146, 258)))
    a4 = rect(0, 0, 190, 280, "url(#night)") + "".join(circ(f"{R.uniform(4, 186):.1f}", f"{R.choice((R.uniform(4, 44), R.uniform(140, 165))):.1f}", f"{R.uniform(.5, 1.5):.1f}", "#f6e2ae") for _ in range(56)) + path("M160 12a15 15 0 1 0 12 23a12 12 0 0 1-12-23z", "#f6d98d") + bowl(95, 200, 150, "bY") + heap(95, 200, 150, 56, moon)
    P, M = "Poppins", "Montserrat"
    body = box(0, 0, "#f3b233", "#b4372a", "", "#7a2219", [("Golden", 40, 34, "#fbf1d6", P, 700, 0), ("LOOPS", 76, 38, "#f8c646", P, 700, 4), ("Toasted oats with honey", 118, 9.2, "#7a2219", M, 700, 0)], a1, "NET WT 12 OZ (340 g)", "#fbf1d6", "Golden Loops") + box(250, 0, "#bfe0d4", "#2f7d74", "", "#1d4f49", [("Berry", 56, 46, "#a72642", P, 700, 0), ("Flakes", 98, 46, "#1d4f49", P, 700, 0), ("Crisp whole wheat, real fruit", 118, 8.6, "#1d4f49", M, 700, 0)], a2, "NET WT 11 OZ (312 g)", "#f3f0e2", "Berry Flakes") + box(500, 0, "#efe4cd", "#26443c", "", "#efe4cd", [("OAT &amp; ALMOND", 58, 15, "#efe4cd", "Libertinus Serif Display", 700, 1), ("Clusters", 90, 32, "#d9b572", "Libertinus Serif Display", 700, 0), ("Slow baked in small batches", 128, 8.6, "#5c4326", M, 700, 0)], a3, "NET WT 14 OZ (397 g)", "#d9b572", "Oat Clusters") + box(0, 290, "#2b2350", "#5a2f22", "", "#f6e2ae", [("Cocoa", 82, 44, "#f6e2ae", P, 700, 0), ("MOONS", 118, 36, "#e59a4f", P, 700, 4), ("Crunchy corn with dark cocoa", 134, 8.4, "#f6e2ae", M, 700, 0)], a4, "NET WT 13 OZ (369 g)", "#f6e2ae", "Cocoa Moons")
    sheet("label-pantry-boxes", 800, body, grad("mint", "#cfeade", "#8fc9b8") + grad("night", "#1f1a42", "#5b3a6b") + grad("bB", "#3c74a8", "#254e78") + grad("bW", "#fbfaf6", "#cfd6d4") + grad("bG", "#3a6156", "#22403a") + grad("bY", "#e59a4f", "#b86a2c") + rad("blue", "#7f8cc4", "#3b4785", "#232c5c") + rad("red", "#f0685c", "#c92f35", "#96202b"), 2048, 0.40, "Fronts and sides of four made-up cereal boxes. Each has its own place")


# ---------------------------------------------------------------- cans, bags, bottles, jars

def small():
    out = []; W = 236
    def can(x, y, bg, band, ink, name, sub, art, name2=None):
        half = lambda ox: f'<g transform="translate({ox + 59} 50) scale(.76) translate(-59 -50)">' + art + T(59, 30, name, 15.5 if len(name) < 9 else 12.5, ink, "Poppins", 700) + (T(59, 43, name2, 12.5, ink, "Poppins", 700) if name2 else "") + T(59, 95, sub, 5.6, ink, weight=600) + "</g>"; info = facts(121, 14, 42, 70) + "".join(rect(172, 60 + 0, 0, 0, ink) for _ in ()) + rect(170, 58, 34, 24, "#fbfaf5") + "".join(rect(172 + sum(((k * 7) % 3 + 1) * .52 + .5 for k in range(j)), 60, ((j * 7) % 3 + 1) * .52, 18, "#1c1c1c") for j in range(20)) + T(187, 26, "Ready to use.", 4.6, ink, weight=600) + T(187, 33, "Drain and rinse.", 4.6, ink, weight=600) + T(187, 40, "Keep cool and dry.", 4.6, ink, weight=600)
        return at(x, y, W, 98, rect(0, 0, W, 98, bg) + rect(0, 0, W, 7, band) + rect(0, 91.5 + 2, W, 5, band) + half(0) + info)
    tom = "".join(f'<g transform="translate({x} {y}) scale({s})">' + circ(0, 0, 15, "url(#tom)") + path("M-9-13q5 3 9 0q4 3 9 0q-3 5-8 5l-1 4-1-4q-5 0-8-5z", "#4f8a3c") + "</g>" for x, y, s in ((38, 66, .92), (80, 66, .92), (59, 68, 1.12)))
    pea = "".join(circ(f"{59 + 32 * math.cos(a) * r:.1f}", f"{66 + 13 * math.sin(a) * r:.1f}", 5.2, "url(#pea)") + path(f"M{59 + 32 * math.cos(a) * r - 1.5:.1f} {66 + 13 * math.sin(a) * r - 2.5:.1f}q1.5 2.6 3 0", "none", 'stroke="#a97f3c" stroke-width=".8"') for a, r in sorted(((k * 2.4, math.sqrt((k + .5) / 34)) for k in range(34)), key=lambda q: math.sin(q[0]) * q[1]))
    corn = "".join(f'<g transform="translate({x} 65) rotate({t})">' + path("M-27 0q6-11 27-10t27 10q-6 11-27 10t-27-10z", "#e3a21f") + "".join(rect(-21 + i * 5.1, -7.6 + j * 5.2, 4.5, 4.6, "url(#corn)", 1.8) for i in range(9) for j in range(3)) + path("M-30 0q10-14 24-12q-14 6-14 12t14 12q-14 2-24-12z", "#6d9a3f") + "</g>" for x, t in ((56, -14), (63, 10)))
    bean = "".join(f'<ellipse cx="{59 + 32 * math.cos(a) * r:.1f}" cy="{66 + 12 * math.sin(a) * r:.1f}" rx="6" ry="3.8" transform="rotate({(k * 67) % 180} {59 + 32 * math.cos(a) * r:.1f} {66 + 12 * math.sin(a) * r:.1f})" fill="url(#bean)"/>' for k, a, r in ((k, k * 2.4, math.sqrt((k + .5) / 32)) for k in range(32)))
    coco = circ(46, 65, 19, "#5b3a22") + circ(46, 65, 16, "#fbfaf4") + f'<ellipse cx="46" cy="67" rx="11" ry="9" fill="#e6e6dc"/>' + path("M66 82q-6-24 8-30q18 2 16 24q-8 10-24 6z", "#6b4529") + path("M72 58q10 0 14 12", "none", 'stroke="#8c6038" stroke-width="1.4"') + path("M20 50q16-14 34-4q-18-2-26 12zM98 46q-14-10-28 0q14-4 24 8z", "#3d7a4d")
    out += [can(0, 0, "#f4ead2", "#b22f22", "#8d2218", "Tomatoes", "WHOLE PEELED, 14.5 OZ (411 g)", tom), can(250, 0, "#2f6f6a", "#e8b04a", "#f6ecd2", "Chickpeas", "NO SALT ADDED, 15 OZ (425 g)", pea), can(0, 104, "#f6d25c", "#2f6a3a", "#2a5a32", "Sweet Corn", "CRISP KERNELS, 15 OZ (425 g)", corn), can(250, 104, "#a63a2c", "#f0dfb8", "#f8ead0", "Black Beans", "SEASONED, 15 OZ (425 g)", bean), can(0, 208, "#cfe6ea", "#2c5f73", "#234c5d", "Coconut", "UNSWEETENED, 13.5 FL OZ (400 ml)", coco, "Milk")]
    def tag(x, y, w, h, bg, ink, a, b, accent, za=None): return at(x, y, w, h, rect(0, 0, w, h, bg) + f'<rect x="2.4" y="2.4" width="{w - 4.8}" height="{h - 4.8}" fill="none" stroke="{accent}" stroke-width=".9"/>' + T(w / 2, h * .52, a, za or min(h * .34, w / len(a) * 1.45), ink, "Libertinus Serif Display", 700) + T(w / 2, h * .76, b, 5.6, ink, weight=600, spacing=.3))
    # bag labels 100 x 60
    out += [tag(250, 208, 100, 60, "#1f3f63", "#f4ead2", "Penne", "SEMOLINA PASTA, 1 LB", "#d9b572"), tag(356, 208, 100, 60, "#8d2f24", "#f4ead2", "Spaghetti", "SEMOLINA PASTA, 1 LB", "#d9b572"), tag(250, 274, 100, 60, "#f1e7cf", "#6a4a22", "Lentils", "DRY, 1 LB (454 g)", "#b8742f")]
    # bottle labels 78 x 92
    olive = path("M20 60q18-20 42-18", "none", 'stroke="#5e7033" stroke-width="1.6"') + "".join(f'<ellipse cx="{x}" cy="{y}" rx="7.4" ry="2.6" transform="rotate({t} {x} {y})" fill="#7d9148"/>' for x, y, t in ((26, 50, -70), (34, 60, 30), (40, 42, -60), (50, 54, 35), (58, 38, -25))) + circ(33, 66, 4.6, "#4f5e2a") + circ(46, 61, 4.6, "#66743a")
    grape = "".join(circ(39 + x * 4.4, 46 + y * 6, 4, "#5b2440") + circ(38 + x * 4.4, 45 + y * 6, 1.2, "#9a5a7e") for y, row in enumerate(((-2, 0, 2), (-1, 1), (0,))) for x in row) + path("M39 42q0-6 5-8", "none", 'stroke="#5e7033" stroke-width="1.6"'); flower = "".join(f'<ellipse cx="39" cy="42" rx="3.4" ry="8" transform="rotate({k * 30} 39 52)" fill="#e9ac2f"/>' for k in range(12)) + circ(39, 52, 6.4, "#5b3a1e")
    for x, bg, ink, a, b, c, art in ((0, "#f3ecd8", "#44521f", "Olive Oil", "EXTRA VIRGIN, 500 ml", "#7d9148", olive), (84, "#ead9c4", "#5b2440", "Red Wine Vinegar", "AGED IN OAK, 500 ml", "#5b2440", grape), (168, "#fbf6e4", "#7a4a12", "Sunflower Oil", "COLD PRESSED, 500 ml", "#e9ac2f", flower)): out.append(at(x, 312, 78, 92, rect(0, 0, 78, 92, bg) + f'<rect x="3" y="3" width="72" height="86" fill="none" stroke="{c}" stroke-width="1"/>' + art + T(39, 25, a, 13 if len(a) < 13 else 8.6, ink, "Libertinus Serif Display", 700) + T(39, 82, b, 4.6, ink, weight=600)))
    # jar labels 62 x 36, spice labels 34 x 26
    for k, a in enumerate(("Rice", "Beans", "Oats", "Flour")): out.append(at(250 + (k % 2) * 68, 340 + (k // 2) * 42, 62, 36, rect(0, 0, 62, 36, "#f4f1e8") + '<rect x="2" y="2" width="58" height="32" rx="1.5" fill="none" stroke="#2b2b2b" stroke-width=".7"/>' + T(31, 23, a, 14, "#2b2b2b", "Libertinus Serif Display", 700)))
    for k, (a, c) in enumerate((("Paprika", "#b5402a"), ("Cumin", "#a67a3c"), ("Oregano", "#6c7a42"), ("Turmeric", "#d29a24"), ("Pepper", "#3a3632"), ("Cinnamon", "#8a4f2a"))): out.append(at((k % 6) * 40, 414, 34, 26, rect(0, 0, 34, 26, "#f4f1e8") + rect(0, 0, 34, 5, c) + T(17, 17.5, a, 6.0, "#2b2b2b", "Poppins", 700) + T(17, 22.6, "GROUND" if k not in (2,) else "DRIED", 2.7, "#6b6b66", weight=600, spacing=.5)))
    out.append(at(400, 274, 90, 60, rect(0, 0, 90, 60, "#f1e7cf")))
    sheet("label-pantry-small", 500, "\n".join(out), rad("tom", "#f58a6a", "#d93b28", "#a8241a") + rad("pea", "#f3dca4", "#d9b56c", "#b48a44") + rad("corn", "#fbe07a", "#f0b92f") + rad("bean", "#6a5a66", "#2b2228", "#151014"), 2048, 0.42, "Labels of cans, bags, bottles, jars, and spices with made-up designs. Each has its own place")


games(); boxes(); small()
