"""Builds the other outfits of the people, all but the first in the list, which build.py makes with the person.

    pipeline/capped.sh 9 assets/people/outfits.py [person-a ...] [--files] [--only 8]

Writes outfits/<id>-<n>.glb, the material cloth-people-<letter>-<n>, and outfits/outfits.json with the names. Short sleeves show more of the skin, so such an
outfit names another skin. --only: just this one, the others stay. The last one of everybody is for the shower, and the closets do not show it. --files: the clothes are sewn already, in build/people-work/wear-<id>-<n>. Only writes the files. Afterwards run pipeline/people.py.
"""
import hashlib, json, os, pathlib, subprocess, sys
import numpy as np
import glb, materials

HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = HERE / "outfits"; OUT.mkdir(exist_ok=True); BLENDER = os.environ.get("BLENDER_BIN", str(ROOT / ".tools/blender/blender"))


def sew(who, n, folder):
    folder.mkdir(parents=True, exist_ok=True); env = {**os.environ, "WEAR": str(n)}
    for c in ([sys.executable, HERE / "finish.py", "cut", who, folder], [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", HERE / "drape.py", "--", folder / f"{who}-cut.npz", folder / f"{who}-cloth.npz"], [sys.executable, HERE / "finish.py", "sew", who, folder, "2048"]): subprocess.run([str(a) for a in c], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)



GRAIN = {"knit": 1, "rib": 0.8, "sherpa": 0.9, "waffle": 0.7, "fleece": 0.35}      # how much of a knit shows on the sleeves of the visitor's own arms


def arm(top):
    """What the visitor sees of an outfit on their own arms, for web/src/engine/arms.ts. In meters."""
    under = top.get("layer") if top["cut"] == "long" else None; o = under or top; bars, checks = o.get("bars"), None if under else o.get("checks"); color = (None if under else top.get("sleeve_color")) or o["color"]; cuff = None if under else top.get("cuff_color")
    return {"color": color, **({"cuff": cuff} if cuff and cuff != color else {}), **({"bare": True} if top["cut"] != "long" else {}), "grain": GRAIN.get(top.get("cloth"), 0.15),
            **({"bars": {"color": bars["color"], "every": bars["every_mm"] / 1000, "wide": bars["wide_mm"] / 1000}} if bars else {}), **({"checks": {"color": checks["color"], "line": checks["line"], "every": checks["every_mm"] / 1000, "wide": checks["wide_mm"] / 1000}} if checks else {})}


only = int(sys.argv[sys.argv.index("--only") + 1]) if "--only" in sys.argv else None
args = [a for a in sys.argv[1:] if a.startswith("person-")] or sorted(p.stem for p in HERE.glob("person-?.json")); names = json.loads((OUT / "outfits.json").read_text()) if (OUT / "outfits.json").exists() else {}
for who in args:
    skins = {}; before = names.get(who, []); names[who] = []; first = next((b["skin"] for b in before if b.get("skin")), None)      # all short sleeves show the same skin
    for n, o in enumerate(json.loads((HERE / f"{who}.json").read_text())["outfits"]):
        folder = ROOT / f"build/people-work/wear-{who}-{n}"
        if only is not None and n != only: names[who].append(before[n]); continue
        if "--files" not in sys.argv: sew(who, n, folder)
        key = hashlib.md5((folder / f"{who}-skin-color.png").read_bytes()).hexdigest(); fresh = key not in skins; skin = skins.setdefault(key, f"skin-{who}{f'-{n}' if n else ''}")
        if only is not None and (first or o["top"]["cut"] == "long"): skin, fresh = first if o["top"]["cut"] != "long" else f"skin-{who}", False
        names[who].append({"name": o["name"], "arm": arm(o["top"]), **({"for": o["for"]} if o.get("for") else {}), **({"skin": skin} if skin != f"skin-{who}" else {})})
        if not n: continue      # build.py has made this one
        if fresh: materials.skin(folder, who, skin)
        materials.cloth(folder, who, f"cloth-people-{who[-1]}-{n}"); glb.person(who, folder, OUT / f"{who}-{n}.glb")
(OUT / "outfits.json").write_text(json.dumps(names, indent=1) + "\n")
