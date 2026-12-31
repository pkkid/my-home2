#!/usr/bin/env bash
# Renders the TV's own program and writes build/pack/tv/loop.mp4. Give frame numbers to render only those, for a look.
set -euo pipefail
cd "$(dirname "$0")/../.."
render() { flock build/gpu.lock "${BLENDER_BIN:-.tools/blender/blender}" -b -P media/tv-loop/build.py -- "$@" > build/tv.log 2>&1 || { tail -20 build/tv.log; exit 1; }; }
[ $# -gt 0 ] && { render "$@"; exit 0; }
for _ in 1 2 3 4 5 6 7 8; do render; sleep 1; done      # 90 frames at a time
uv run -q --with numpy media/tv-loop/music.py build/tv/music.wav
mkdir -p build/pack/tv
ffmpeg -v error -y -framerate 30 -i build/tv/frames/%04d.png -i build/tv/music.wav -map_metadata -1 -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p -g 60 -movflags +faststart -c:a aac -b:a 128k -shortest build/pack/tv/loop.mp4
ls -la build/pack/tv/loop.mp4
