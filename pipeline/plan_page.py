#!/usr/bin/env python3
"""Makes build/review/plan.html: the plans of both floors and the yard, with what is in each room. For the owner to check.
    uv run --with shapely pipeline/plan_page.py
Only drawings and text from house/, no frames from the videos."""
import html, json, re
from house import H, LAYOUT, LIGHTS, ROOMS, ROOT, draw, draw_yard, name_of

OUT = ROOT / "build/review"; OUT.mkdir(parents=True, exist_ok=True); e = html.escape
SKIP = re.compile("outlet|register|hatch|hose-bib|vent|line-set|tank-box")
OUTSIDE = {"front": "Front", "deck": "Deck", "backyard": "Back yard", "shed": "Shed", "swing-set": "Swing set"}
inches = lambda v: f"{v / 0.0254:.0f}"


def first(text): return re.split(r"(?<=[a-z)])[.:;] ", text.strip(), maxsplit=1)[0].rstrip(".")


def panel(r):
    d = LAYOUT.get(r, {}); out = [f"<h3>{e(ROOMS[r]['name'] if r in ROOMS else OUTSIDE[r])}</h3>"]; walls = (d.get("finishes") or {}).get("walls") or {}
    if r in ROOMS and ROOMS[r].get("why"): out.append(f"<p class=soft>{e(ROOMS[r]['why'])}</p>")
    colors = list(dict.fromkeys(c for v in (walls.values() if isinstance(walls, dict) else [walls]) if isinstance(v, str) for c in re.findall("#[0-9a-f]{6}", v)))
    if colors and r in ROOMS: out.append("<p>Wall paint " + " ".join(f'<i class=sw style="background:{c}" title="{c}"></i>' for c in colors) + "</p>")
    groups = {}
    for f in d.get("items", []):
        if not SKIP.search(f["asset"]): groups.setdefault(name_of(f), []).append(f)
    big = sorted(groups.items(), key=lambda g: -max(f["size"][0] * f["size"][2] + f["size"][0] * f["size"][1] for f in g[1]))
    if big: out.append("<h4>Furniture and fixtures</h4><table>" + "".join(f"<tr><td>{e(n)}{f' <b>x{len(g)}</b>' if len(g) > 1 else ''}</td><td class=num>{' x '.join(inches(v) for v in g[0]['size'])}</td></tr>" for n, g in big) + "</table>")
    art = [a for a in d.get("art", []) if a.get("picture")]
    if art: out.append("<h4>On the walls</h4><ul>" + "".join(f"<li>{e(t)}</li>" for t in dict.fromkeys(first(a["picture"]) for a in art)) + "</ul>")
    top = d.get("surfaces") or {}; names = {f["id"]: name_of(f) for f in d.get("items", [])}
    rows = [(names.get(k, k.replace("-", " ").capitalize()), v if isinstance(v, str) else ", ".join(v)) for k, v in top.items()] if isinstance(top, dict) else []
    if rows: out.append("<h4>On the surfaces</h4><ul>" + "".join(f"<li><b>{e(k)}:</b> {e(v) or 'nothing'}</li>" for k, v in rows) + "</ul>")
    return f'<section data-panel="{r}" hidden>' + "".join(out) + "</section>"


plans = {name: draw(level) for name, level in H["plans"].items()}; plans["yard"] = draw_yard()
show = {"basement-floor": ["basement"], "main-floor": [r for r in ROOMS if ROOMS[r]["level"] not in ("upper", "basement") and LAYOUT.get(r, {}).get("items")], "upper-floor": [r for r in ROOMS if ROOMS[r]["level"] == "upper" and LAYOUT.get(r, {}).get("items")], "yard": list(OUTSIDE)}
titles = {"basement-floor": "Basement", "main-floor": "Main floor", "upper-floor": "Upper floor", "yard": "Yard"}
for n in plans: plans[n] = re.sub(r"\.([a-z])\{", rf"#{n} .\1{{", plans[n]).replace("text{", f"#{n} text{{", 1)
ask = [("Bed", "Does it raise only your head, or your feet too? One mattress or two halves?"),
       ("Fire pit", "What does it look like without the cover? A photo is ideal. I assumed a low rectangular fire table."),
       ("Switches", "On the plates with two or three switches, what does each one do? I assumed extras run the ceiling fan, porch, stairs, or deck."),
       ("Property line", "Where are the side and back edges of your yard? Is the netted garden at the far right yours?"),
       ("Keep or remove", "Telescope, bean bag, table saw, and laser cutter stay. The air purifier goes, because it blocks a closet door."),
       ("Basement", "A video of it, whenever you like. The door with the pet flap stays closed until then."),
       ("Pictures of people", "Shown as landscapes in the same frames, unless you say otherwise."),
       ("Soda cans", "I assumed our own green can design, not the real logo.")]
page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Phase 1 review</title><style>
:root{{--bg:#f6f5f2;--ink:#23262a;--soft:#62676d;--line:#dcd9d2;--card:#fff;--accent:#3f5f80;color-scheme:light}}
@media(prefers-color-scheme:dark){{:root{{--bg:#17191c;--ink:#e9e7e2;--soft:#a2a7ad;--line:#33373c;--card:#1f2226;--accent:#8fb2d6;color-scheme:dark}}}}
*{{box-sizing:border-box}}[hidden]{{display:none!important}}.view>*{{min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}}main{{max-width:1480px;margin:auto;padding:32px 20px 64px}}
h1{{font-size:30px;line-height:1.2;margin:0 0 8px}}h2{{font-size:20px;margin:40px 0 10px}}h3{{font-size:18px;margin:0 0 6px}}h4{{font-size:14px;margin:18px 0 4px;color:var(--soft)}}p{{margin:0 0 10px;max-width:70ch}}.soft{{color:var(--soft)}}
.tabs{{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 10px}}.tabs button{{font:inherit;font-size:14px;padding:6px 12px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink);cursor:pointer}}.tabs [aria-pressed=true]{{background:var(--accent);border-color:var(--accent);color:var(--bg)}}
.view{{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:24px;align-items:start}}.sheet{{background:#fff;border:1px solid var(--line);border-radius:8px;overflow-x:auto}}.sheet svg{{display:block;width:100%;min-width:620px;height:auto}}#yard svg{{max-width:760px;margin:auto}}
.r{{cursor:pointer}}.sheet .r:hover,.sheet .r.on{{fill:#e6eef6!important}}aside{{max-height:82vh;overflow:auto;padding-right:6px;font-size:14px}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:4px 0;border-bottom:1px solid var(--line);vertical-align:top;text-align:left;font-weight:400}}.num{{text-align:right;white-space:nowrap;color:var(--soft);font-variant-numeric:tabular-nums;padding-left:12px}}
ul{{padding-left:18px;margin:0}}li{{margin:3px 0}}.sw{{display:inline-block;width:26px;height:18px;border-radius:4px;border:1px solid var(--line);vertical-align:-3px}}.key span{{margin-right:16px;white-space:nowrap}}.dot{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px}}
.ask{{max-width:900px}}.ask th{{width:170px;font-weight:600;padding:9px 16px 9px 0}}.ask td{{padding:9px 0}}
@media(max-width:980px){{.view{{grid-template-columns:minmax(0,1fr)}}aside{{max-height:none}}}}
</style><main><h1>Phase 1: your house, measured</h1>
<p>Seen from the street, which is at the bottom. Please check that every room, door, window, and main piece of furniture is in the right place. Pick a room to see what is in it. Sizes in the list are inches: width x depth x height.</p>
<div class="tabs" id="floors">{"".join(f'<button data-floor="{n}" aria-pressed="false">{titles[n]}</button>' for n in plans)}</div>
<p class="soft key" style="max-width:none"><span><i class="dot" style="background:#ffcf5a"></i>light</span><span><i class="dot" style="background:#c0392b"></i>wall switch</span><span><i class="dot" style="background:#d9d9d9;border-radius:2px"></i>baseboard heater</span><span style="white-space:normal">dashed: rugs, curtains, and things high on the wall or ceiling</span></p>
<div class="view"><div>{"".join(f'<div class="sheet" id="{n}" hidden>{s}</div>' for n, s in plans.items())}</div>
<aside>{"".join(f'<div class="tabs rooms" data-for="{n}" hidden>' + "".join(f'<button data-room="{r}" aria-pressed="false">{e(ROOMS[r]["name"] if r in ROOMS else OUTSIDE[r])}</button>' for r in rs) + "</div>" for n, rs in show.items())}{"".join(panel(r) for rs in show.values() for r in rs)}</aside></div>
<h2>Questions only you can answer</h2><p>None of these hold up the next phase. I use the assumption until you tell me.</p><table class="ask">{"".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in ask)}</table>
<h2>How sure the measurements are</h2><ul><li>Rooms follow the sizes printed on your floor plan, within 1.5 inches. The living room is 3 inches deeper.</li><li>The loft is 7.5 inches shallower than printed. The printed upstairs sizes add up to more than the house has.</li><li>Furniture is placed from the videos, usually within 2 to 4 inches.</li><li>The yard is rougher: within about 2 feet near the house and 6 feet by the woods.</li></ul>
</main><script>
const $=(q,o=document)=>[...o.querySelectorAll(q)],start={{"basement-floor":"basement","main-floor":"living","upper-floor":"primary-bedroom","yard":"deck"}};
function room(r){{$("[data-panel]").forEach(p=>p.hidden=p.dataset.panel!==r);$("[data-room]").forEach(b=>b.tagName==="BUTTON"?b.setAttribute("aria-pressed",b.dataset.room===r):b.classList.toggle("on",b.dataset.room===r));document.querySelector("aside").scrollTop=0}}
function floor(n){{$(".sheet").forEach(s=>s.hidden=s.id!==n);$("[data-floor]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.floor===n));$(".rooms").forEach(t=>t.hidden=t.dataset.for!==n);room(start[n])}}
$("[data-floor]").forEach(b=>b.onclick=()=>floor(b.dataset.floor));$("[data-room]").forEach(b=>b.onclick=()=>{{if($(`[data-panel="${{b.dataset.room}}"]`).length)room(b.dataset.room)}});floor("main-floor");
</script></html>"""
(OUT / "plan.html").write_text(page); print("build/review/plan.html", len(page) // 1024, "KB")
