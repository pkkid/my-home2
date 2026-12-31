#!/usr/bin/env bash
# Downloads the pinned tools into .tools/ and checks each one. No root needed.
# Git LFS comes from the system: sudo dnf install git-lfs && git lfs install
# Safe to run again: finished tools are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."
T="$PWD/.tools"; mkdir -p "$T/downloads"

BLENDER=5.3.1
KTX=4.4.2

fetch() { [ -s "$2" ] || { curl -fL --retry 3 -sS -o "$2.part" "$1"; mv "$2.part" "$2"; }; }

blender() {
  [ -x "$T/blender/blender" ] && return
  local f="blender-$BLENDER-linux-x64.tar.xz" u="https://download.blender.org/release/Blender${BLENDER%.*}"
  fetch "$u/$f" "$T/downloads/$f"
  fetch "$u/blender-$BLENDER.sha256" "$T/downloads/blender.sha256"
  (cd "$T/downloads" && grep " $f\$" blender.sha256 | sha256sum -c -)
  mkdir -p "$T/blender" && tar -xJf "$T/downloads/$f" -C "$T/blender" --strip-components=1
}
ktx() {
  [ -x "$T/ktx/bin/ktx" ] && return
  local f="KTX-Software-$KTX-Linux-x86_64.tar.bz2" u="https://github.com/KhronosGroup/KTX-Software/releases/download/v$KTX"
  fetch "$u/$f" "$T/downloads/$f"; fetch "$u/$f.sha1" "$T/downloads/$f.sha1"
  echo "$(grep -oE '[0-9a-f]{40}' "$T/downloads/$f.sha1" | head -1)  $T/downloads/$f" | sha1sum -c -
  mkdir -p "$T/ktx" && tar -xjf "$T/downloads/$f" -C "$T/ktx" --strip-components=1
}
craft() {
  local n="$1" a="$HOME/Sources/appimages/$1.appimage"
  [ -e "$T/$n/usr/bin/$n-cli" ] && return
  local tmp; tmp=$(mktemp -d "$T/x.XXXX")
  (cd "$tmp" && "$a" --appimage-extract >/dev/null)
  mv "$tmp/squashfs-root" "$T/$n"; rmdir "$tmp"
}

pids=()
for job in blender ktx "craft texturecraft" "craft materialcraft"; do $job & pids+=($!); done
fail=0; for p in "${pids[@]}"; do wait "$p" || fail=1; done
[ $fail = 0 ] || { echo "setup failed" >&2; exit 1; }
rm -rf "$T/downloads"
echo "tools ready in $T"
