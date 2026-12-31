#!/usr/bin/env -S uv run --quiet --with pillow python
"""Makes the review page of a room, build/review/<room>.html, from rooms/<room>/review.json: video frames beside browser pictures.

    pipeline/review_room.py <room> shots       lists the browser pictures it needs, for web/tools/shots.mjs
    pipeline/review_room.py <room>             writes the page. Pictures come from build/<room>/browser

The page holds private frames, so it stays in build/."""
import html, json, pathlib, subprocess, sys
from PIL import Image

root = pathlib.Path(__file__).resolve().parent.parent; room = sys.argv[1]; R = json.loads((root / "rooms" / room / "review.json").read_text()); cfg = json.loads((root / "build" / room / "scene.json").read_text())
lamps = "+".join(k for k in cfg["lamps"] if not cfg["lamps"][k].get("tv")); full = lambda s: s[:-3] + lamps if s.endswith(":all") else s
wanted = [p["shot"] for p in R["pairs"]] + [f"{R['times']['camera']}:{t}:{l}" for _, t, l in R["times"]["shots"]] + [s for _, s in R["gallery"]]
if "shots" in sys.argv[2:]: print(" ".join(dict.fromkeys(map(full, wanted)))); sys.exit()
out = root / "build/review/img" / room; out.mkdir(parents=True, exist_ok=True); esc = html.escape


def shot(s):
    name = s.replace(":", "_") + ".jpg"; Image.open(root / "build" / room / "browser" / (full(s).replace(":", "_") + ".png")).convert("RGB").save(out / name, quality=90); return f"img/{room}/{name}"


def frame(p):
    if "photo" in p: im = Image.open(root / p["photo"]).convert("RGB"); name = pathlib.Path(p["photo"]).stem + ".jpg"
    else: name = f"{p['video']}-{p['at']}.jpg"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(p["at"]), "-i", root / "reference" / f"{p['video']}.mp4", "-frames:v", "1", "-map_metadata", "-1", out / "tmp.png"], check=True); im = Image.open(out / "tmp.png").convert("RGB")
    im.thumbnail((1600, 1200)); im.save(out / name, quality=88); (out / "tmp.png").unlink(missing_ok=True); return f"img/{room}/{name}"


pic = lambda src, cap: f'<figure><a href="{src}" target="_blank"><img src="{src}" alt="{esc(cap)}" loading="lazy"></a><figcaption>{esc(cap)}</figcaption></figure>'
pairs = "".join(f'<section class="pair"><h3>{esc(p["title"])}</h3>{"<p>" + esc(p["note"]) + "</p>" if p["note"] else ""}<div class="two">{pic(frame(p), "Your photo" if "photo" in p else "Video")}{pic(shot(p["shot"]), "Browser")}</div></section>' for p in R["pairs"])
times = "".join(pic(shot(f"{R['times']['camera']}:{t}:{l}"), n) for n, t, l in R["times"]["shots"]); gallery = "".join(pic(shot(s), n) for n, s in R["gallery"])
numbers = root / "build" / room / "numbers.json"; rows = "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td><td>{esc(c)}</td></tr>" for a, b, c in json.loads(numbers.read_text())) if numbers.exists() else ""
page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(R["title"])}: review</title>
<style>
:root {{ color-scheme: light dark; --page: light-dark(#f5f4f1, #1a1b1c); --text: light-dark(#26282a, #e6e4df); --soft: light-dark(#666a6c, #a3a5a4); --line: light-dark(#d9d6cf, #37393a); }}
body {{ margin: 0; background: var(--page); color: var(--text); font: 16px/1.55 system-ui, sans-serif; }} main {{ max-width: 1400px; margin: 0 auto; padding: 40px 24px 80px; }}
h1 {{ font-size: 34px; line-height: 1.15; margin: 0 0 8px; }} h2 {{ font-size: 22px; margin: 56px 0 14px; }} h3 {{ font-size: 17px; margin: 28px 0 4px; }} p {{ margin: 0 0 10px; max-width: 70ch; color: var(--soft); }}
.two, .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr)); gap: 14px; }} figure {{ margin: 0; }} img {{ width: 100%; aspect-ratio: 16 / 9; object-fit: cover; border-radius: 6px; display: block; }} figcaption {{ font-size: 14px; color: var(--soft); padding-top: 5px; }}
table {{ border-collapse: collapse; }} th, td {{ text-align: left; padding: 7px 28px 7px 0; border-bottom: 1px solid var(--line); font-weight: 400; font-variant-numeric: tabular-nums; }}
</style><main><h1>{esc(R["title"])}</h1><p>{esc(R["lead"])}</p><h2>Beside the real room</h2>{pairs}<h2>Four times of day</h2><div class="grid">{times}</div><h2>Around the room</h2><div class="grid">{gallery}</div>
{'<h2>Measurements</h2><table><tr><th>What</th><th>Measured</th><th>Budget</th></tr>' + rows + '</table>' if rows else ''}</main></html>"""
(root / "build/review" / f"{room}.html").write_text(page); print(root / "build/review" / f"{room}.html")
