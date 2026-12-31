#!/usr/bin/env bash
# Everything a room needs after its layout or lights changed:  pipeline/room.sh <chunk>
# Lights are put together, the layout is checked, the blockout is made again (furniture gets its height, seats, and way out from it), and the chunk is built.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p build; chunk=$1
export UV_LINK_MODE=copy; U="uv run -q --with shapely --with numpy --with scipy --with manifold3d"
flock build/blockout.lock bash -c "python3 pipeline/merge_lights.py && $U pipeline/house.py check > build/check.txt; $U pipeline/blockout.py > build/blockout.txt; tail -1 build/blockout.txt | grep -q problems" || { tail -15 build/blockout.txt; exit 1; }
ids=$(python3 - "$chunk" <<'P'
import json,sys
c=json.load(open("rooms/house/scene.json"))["chunks"][sys.argv[1]]; print("|".join([*c["rooms"],*c.get("inside",[])]))
P
)
echo "Notes on $chunk (all of them: build/check.txt, build/blockout.txt):"; grep -hE "($ids)" build/check.txt build/blockout.txt | head -40 || true
pipeline/run.sh room "$chunk"
