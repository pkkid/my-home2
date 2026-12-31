#!/usr/bin/env -S uv run --quiet --python 3.12 --with pillow python
"""Review page of the whole house: every place of the room menu at all three times of day.

    pipeline/review_house.py shots          the list for web/tools/shots.mjs
    pipeline/review_house.py <folder>       makes build/review/house.html from the pictures in that folder
"""
import html, json, pathlib, sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent; CFG = json.loads((ROOT / "build/pack/house/scene.json").read_text()); TIMES = list(CFG["times"])
if len(sys.argv) < 2: sys.exit(__doc__)
if sys.argv[1] == "shots": print(*(f"{p['camera']}:{t}:start" for p in CFG["places"] for t in TIMES)); sys.exit()

src = pathlib.Path(sys.argv[1]); out = ROOT / "build/review"; img = out / "img/house"; img.mkdir(parents=True, exist_ok=True); parts, floors = [], []
for p in CFG["places"]:
    if p["floor"] not in floors: floors.append(p["floor"]); parts.append(f"<h2>{html.escape(p['floor'])}</h2>")
    pics = []
    for t in TIMES:
        f = next(iter(src.glob(f"{p['camera']}_{t}_*")), None)
        if f: Image.open(f).convert("RGB").resize((1280, 720), Image.LANCZOS).save(img / f"{p['camera']}-{t}.webp", quality=86); pics.append(f'<figure><a href="img/house/{p["camera"]}-{t}.webp"><img loading="lazy" src="img/house/{p["camera"]}-{t}.webp" alt="{html.escape(p["name"])}, {t}"></a><figcaption>{t.capitalize()}</figcaption></figure>')
    if pics: parts.append(f"<section><h3>{html.escape(p['name'])}</h3><div>{''.join(pics)}</div></section>")
(out / "house.html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>The house, all rooms</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui,sans-serif;max-width:1500px;margin:0 auto;padding:24px;background:light-dark(#f6f5f2,#17181a);color:light-dark(#222,#ddd)}}
h1{{font-size:26px;margin:0 0 4px}}h2{{font-size:20px;margin:40px 0 0}}h3{{font-size:16px;margin:20px 0 8px}}section>div{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px}}figure{{margin:0}}img{{width:100%;display:block;border-radius:6px}}figcaption{{font-size:13px;opacity:.7;margin-top:4px}}</style>
<h1>The house, all rooms</h1><p>Straight from the browser, with the lights that are on when a visitor arrives. Click a picture to see it larger.</p>{''.join(parts)}</html>""")
print(out / "house.html")
