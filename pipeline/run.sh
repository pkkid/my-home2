#!/usr/bin/env bash
# pipeline/run.sh <scene> build|facing|bake|reference [args], or: pipeline/run.sh asset <id> [args], or: pipeline/run.sh room <chunk>, or: pipeline/run.sh quick <chunk>. Bakes and renders take the GPU lock (the asset builder does so itself, only for its photos).
set -euo pipefail
cd "$(dirname "$0")/.."
B=.tools/blender/blender; scene=$1; step=${2:-}; shift; if [ $# -gt 0 ]; then shift; fi
bl() { set +e; "$B" -b "$@" 2>&1 | grep --line-buffered -vE '^$|Baking map saved|DeprecationWarning|use_nodes = True|INFO:|^Blender (quit|5)|\| (Read|Saved)|^[0-9:.]+ +(bake|render|cycles)' ; local r=("${PIPESTATUS[@]}"); set -e; return "${r[0]}"; }
mkdir -p build
case $scene in asset|room|whole|look) if [ -z "${IN_SLOT:-}" ]; then exec pipeline/slot.sh "$0" "$scene" ${step:+"$step"} "$@"; fi ;; esac      # at most four at a time, see slot.sh
if [ "$scene" = asset ]; then bl --factory-startup --python-exit-code 1 -P pipeline/bl/asset.py -- "$step" "$@"; exit; fi
if [ "$scene" = room ]; then bl --factory-startup --python-exit-code 1 -P pipeline/bl/room.py -- "$step" "$@" | grep -vE "import|Draco|INFO|DEBUG|^\s*$"; exit; fi
if [ "$scene" = standing ]; then for c in "$step" "$@"; do echo "$c"; bl --factory-startup --python-exit-code 1 -P pipeline/bl/room.py -- "$c" --standing | grep -E "FLOATS|EDGE|rror" || true; done; exit; fi      # things over the edge of what they stand on
if [ "$scene" = quick ]; then "$0" house _bake --rooms "$step" --live --batch | grep -E "LIVE|rror"; exit; fi      # new light for furniture that moved
if [ "$scene" = whole ]; then bl --factory-startup --python-exit-code 1 -P pipeline/bl/whole.py; ./pipeline/against_walls.py; exit; fi
if [ "$scene" = look ]; then flock build/gpu.lock .tools/blender/blender -b --factory-startup --python-exit-code 1 -P pipeline/bl/look.py -- "$step" "$@" 2>&1 | grep -E "picture|rror"; exit; fi      # quick pictures
if [ "$scene" = rest ]; then bl --factory-startup --python-exit-code 1 -P pipeline/bl/rest.py -- "$step" "$@" | grep -vE "import|Draco|INFO"; exit; fi
if [ "$scene" = cards ]; then flock build/gpu.lock .tools/blender/blender -b --factory-startup --python-exit-code 1 -P pipeline/bl/cards.py -- "$step" | grep -E "Error|error|Saved" ; exit; fi
home=$scene; [ -d "rooms/$scene" ] && home="rooms/$scene"; cfg="build/$scene/scene.json"      # build.py writes the full config there
case $step in
  build) bl --factory-startup --python-exit-code 1 -P "$home/build.py" ;;
  facing) if [ "$scene" = house ]; then for c in "$@"; do echo "$c"; bl "build/house/$c/room.blend" --python-exit-code 1 -P pipeline/bl/facing.py -- "build/house/$c/room.json"; done; exit; fi; bl "build/$scene/scene.blend" --python-exit-code 1 -P pipeline/bl/facing.py -- "$cfg" ;;
  bake) if [ "$scene" = house ]; then exec "$0" house _bake "$@"; fi; flock build/gpu.lock "$0" "$scene" _bake "$@" ;;
  _bake) if [ "$scene" = house ]; then bl --factory-startup --python-exit-code 1 -P pipeline/bl/bake.py -- "$cfg" "$@"; exit; fi; bl "build/$scene/scene.blend" --python-exit-code 1 -P pipeline/bl/bake.py -- "$cfg" "$@" ;;
  reference) flock build/gpu.lock "$0" "$scene" _reference "$@" ;;
  _reference) if [ "$scene" = house ]; then bl --factory-startup --python-exit-code 1 -P pipeline/bl/reference.py -- "$cfg" "build/$scene/reference" "$@"; exit; fi; bl "build/$scene/scene.blend" --python-exit-code 1 -P pipeline/bl/reference.py -- "$cfg" "build/$scene/reference" "$@" ;;
esac
