#!/usr/bin/env -S uv run --quiet --with pillow python
"""Writes build/review/phase-0.html: path-traced pictures and browser pictures under one slider.

    pipeline/review_phase0.py <numbers.json>      numbers come from compare.py and measure.mjs
"""
import json, pathlib, sys
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent; OUT = ROOT / "build/review"; (OUT / "img").mkdir(parents=True, exist_ok=True)
N = json.loads(pathlib.Path(sys.argv[1]).read_text())
VIEWS = [("outside_morning_off", "Outside, morning"), ("outside_midday_off", "Outside, midday"), ("outside_evening_ceiling+table", "Outside, evening"),
         ("outside_night_ceiling+table", "Outside, night"), ("window_midday_off", "Room, midday"), ("window_midday_off_open", "Front door open"),
         ("room_morning_off_open", "Room, morning"), ("room_evening_ceiling+table", "Room, evening, both lights"), ("room_night_table", "Room, night, one lamp"),
         ("mirror_evening_ceiling+table", "Mirror")]
for v, _ in VIEWS:
    for kind in ("reference", "browser"):
        Image.open(ROOT / "build/calibration" / kind / f"{v}.png").convert("RGB").save(OUT / "img" / f"{kind}-{v.replace('+', '-')}.jpg", quality=90)
img = lambda kind, v: f"img/{kind}-{v.replace('+', '-')}.jpg"
tabs = "".join(f'<button role="tab" aria-selected="{str(i == 0).lower()}" data-i="{i}">{t}</button>' for i, (_, t) in enumerate(VIEWS))
panes = "".join(f'<div class="pane" {"" if i == 0 else "hidden"} data-diff="{N["difference"].get(v, "")}"><img src="{img("browser", v)}" alt="{t}, in the browser"><img class="top" src="{img("reference", v)}" alt="{t}, path traced"></div>' for i, (v, t) in enumerate(VIEWS))
rows = lambda r: "".join(f"<tr><th>{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in r)
items = lambda r: "".join(f"<li>{x}</li>" for x in r)
(OUT / "phase-0.html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Phase 0 review</title>
<style>
:root{{--bg:#f6f5f2;--ink:#23262a;--soft:#62676d;--line:#dcd9d2;--card:#fff;--accent:#3f5f80;color-scheme:light}}
@media(prefers-color-scheme:dark){{:root{{--bg:#17191c;--ink:#e9e7e2;--soft:#a2a7ad;--line:#33373c;--card:#1f2226;--accent:#8fb2d6;color-scheme:dark}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1080px;margin:auto;padding:36px 20px 64px}}h1{{font-size:30px;line-height:1.2;margin:0 0 8px}}h2{{font-size:20px;margin:44px 0 10px}}p{{margin:0 0 12px;max-width:68ch}}.soft{{color:var(--soft)}}
.tabs{{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 10px}}.tabs button{{font:inherit;font-size:14px;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);cursor:pointer}}
.tabs button[aria-selected=true]{{background:var(--accent);border-color:var(--accent);color:var(--bg)}}
.cmp{{position:relative;aspect-ratio:16/9;overflow:hidden;border-radius:8px;background:#000;--x:50%;touch-action:pan-y}}.pane,.pane img{{position:absolute;inset:0;width:100%;height:100%}}.pane[hidden]{{display:none}}
.pane .top{{clip-path:inset(0 calc(100% - var(--x)) 0 0)}}.bar{{position:absolute;top:0;bottom:0;left:var(--x);width:2px;margin-left:-1px;background:#fff;pointer-events:none}}
.cmp input{{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:ew-resize}}.cmp:focus-within{{outline:3px solid var(--accent);outline-offset:2px}}
.tag{{position:absolute;bottom:10px;padding:3px 9px;border-radius:5px;background:#000a;color:#fff;font-size:13px;pointer-events:none}}.l{{left:10px}}.r{{right:10px}}
table{{border-collapse:collapse;width:100%;max-width:760px}}th,td{{text-align:left;padding:8px 14px 8px 0;border-bottom:1px solid var(--line);vertical-align:top;font-weight:400}}td{{font-variant-numeric:tabular-nums}}thead th{{color:var(--soft);font-size:14px}}
ul{{padding-left:20px;margin:0;max-width:70ch}}li{{margin:5px 0}}code{{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:1px 6px;font-size:14px}}video{{width:100%;border-radius:8px;display:block}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:0 40px}}
</style><main>
<h1>Phase 0: the test room</h1>
<p class="soft">One small building with a room, a door, a window, a mirror, two lights and a planted bed. It is not your house. It proves the methods the house will use.</p>
<h2>Compare with a path-traced picture</h2>
<p>Left of the line is the slow, physically accurate render. Right is the live browser. Drag to compare.</p>
<div class="tabs" role="tablist">{tabs}</div>
<div class="cmp" id="cmp">{panes}<div class="bar"></div><span class="tag l">Path traced</span><span class="tag r">Browser, live</span><input type="range" min="0" max="100" value="50" step="0.2" aria-label="Compare"></div>
<p class="soft" id="diff" style="margin-top:8px"></p>
{f'<h2>The breeze</h2><p>{N["breeze"]}</p><video src="{N["video"]}" controls loop muted playsinline></video>' if N.get("video") else ""}
<h2>What works</h2><ul>{items(N["works"])}</ul>
<h2>Measurements</h2><table><thead><tr><th></th><th>Now</th><th>Target</th></tr></thead><tbody>{rows(N["numbers"])}</tbody></table>
<div class="cols"><div><h2>Not there yet</h2><ul>{items(N["gaps"])}</ul></div><div><h2>Next, if you approve</h2><ul>{items(N["next"])}</ul></div></div>
</main><script>
const c=document.getElementById('cmp'),P=[...c.querySelectorAll('.pane')],B=[...document.querySelectorAll('.tabs button')],d=document.getElementById('diff');
const show=i=>{{P.forEach((p,k)=>p.hidden=k!=i);B.forEach((b,k)=>b.setAttribute('aria-selected',k==i));const v=P[i].dataset.diff;d.textContent=v?'Average difference: '+v+' out of 255 brightness steps.':''}};
B.forEach((b,i)=>b.onclick=()=>show(i));c.querySelector('input').oninput=e=>c.style.setProperty('--x',e.target.value+'%');show(0);
</script></html>""")
print(OUT / "phase-0.html")
