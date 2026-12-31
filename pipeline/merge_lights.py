#!/usr/bin/env python3
"""house/lights/<chunk>.json (lights and switches of one part of the house) become house/lights.json. Edit the parts, never the sum. Parts that are broken stop the merge and are named."""
import json, os, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]; out = {"note": "Written by pipeline/merge_lights.py from house/lights/*.json. Edit those", "lights": [], "switches": [], "automatic": []}; seen = {}
for f in sorted((R / "house/lights").glob("*.json")):
    d = json.loads(f.read_text())
    for k in ("lights", "switches", "automatic"):
        for l in d.get(k, []):
            if "id" in l:
                if l["id"] in seen: sys.exit(f"{l['id']} is in {seen[l['id']]} and in {f.name}")
                seen[l["id"]] = f.name
            out[k].append(l)
t = json.dumps(out, indent=1) + "\n"; f = R / "house/lights.json"
if not f.exists() or f.read_text() != t: q = f.with_suffix(".tmp"); q.write_text(t); os.replace(q, f)
print(len(out["lights"]), "lights,", len(out["switches"]), "switches")
