#!/usr/bin/env bash
# Builds assets of the street without pictures and writes their real size into asset.json:  assets/street-kit/build.sh <id> ...
cd "$(dirname "$0")/../.."
for a in "$@"; do
  r=$(pipeline/capped.sh 4 pipeline/run.sh asset "$a" --no-photos 2>&1 | grep -vE "Draco|MeshOpt"); s=$(grep -oP "size \[\K[^\]]+" <<<"$r" | head -1)
  if grep -q "should be" <<<"$r"; then python3 - "$a" "$s" <<'P'
import json, sys
f = f"assets/{sys.argv[1]}/asset.json"; d = json.load(open(f)); d["size"] = [round(float(v), 3) for v in sys.argv[2].split(",")]; json.dump(d, open(f, "w"), indent=1); open(f, "a").write("\n")
P
    r=$(pipeline/capped.sh 4 pipeline/run.sh asset "$a" --no-photos 2>&1 | grep -vE "Draco|MeshOpt"); fi
  grep -E "size|meshes|PROBLEM|problems|Error|File|error" <<<"$r"
done
