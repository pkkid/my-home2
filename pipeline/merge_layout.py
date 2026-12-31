#!/usr/bin/env python3
"""Takes placements that a helper proposes into a layout: pipeline/merge_layout.py <proposal.json> <room> [--dry]

A proposal is a list of items, or {"replace": [...], "add": [...], "inside": [...], "remove": [ids]}. Items with a known id are updated and keep
their notes (look, seen, basis), all others are added."""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))


def main(source, room, dry=False):
    d = json.loads(pathlib.Path(source).read_text()); d = {"add": d} if isinstance(d, list) else d; f = ROOT / f"house/layout/{room}.json"; L = json.loads(f.read_text())
    for key, news in (("items", [*d.get("replace", []), *d.get("add", []), *d.get("items", [])]), ("inside", d.get("inside", []))):
        have = {i["id"]: i for i in L.setdefault(key, [])} if news or key in L else {}
        for n in news:
            old = have.get(n["id"]); diff = {k: (old.get(k), v) for k, v in n.items() if old.get(k) != v} if old else None
            if old: old.update(n)
            else: L[key].append(n)
            print("  changed" if old else "  new    ", n["id"], ", ".join(f"{k} {a} -> {b}" for k, (a, b) in diff.items()) if old else n["asset"])
    for gone in d.get("remove", []): L["items"] = [i for i in L["items"] if i["id"] != gone]; print("  removed", gone)
    if not dry: write(f, L)


def write(f, L):
    """One line for every short list, so that changes are easy to read."""
    import re
    s = json.dumps(L, indent=1, ensure_ascii=False); s = re.sub(r"\[\s+([-\d.,\s]+?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m[1]) + "]", s); f.write_text(s + "\n")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2], "--dry" in sys.argv)
