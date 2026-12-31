#!/usr/bin/env bash
# Gets what the people are built from into .tools/people/. Both sources are CC0: the base body with its shapes (the assets inside MPFB2; its program
# code is not used), and two packs from the MakeHuman community: patterns for clothes, and shapes for faces.
set -euo pipefail
cd "$(dirname "$0")/../.."; T=.tools/people; mkdir -p "$T/packs"
if [ ! -d "$T/mpfb2/src" ]; then
  curl -fL --retry 3 -o "$T/mpfb2.tar.gz" https://github.com/makehumancommunity/mpfb2/archive/refs/heads/master.tar.gz
  mkdir -p "$T/mpfb2"; tar -xzf "$T/mpfb2.tar.gz" -C "$T/mpfb2" --strip-components 1
fi
get() { [ -n "$(ls -A "$T/packs/$1" 2>/dev/null)" ] && return; curl -fL --retry 3 -o "$T/packs/$1.zip" "$2"; mkdir -p "$T/packs/$1"; unzip -q -n "$T/packs/$1.zip" -d "$T/packs/$1"; }
get makehuman_system_assets https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
get faceunits01 https://files.makehumancommunity.org/functional/faceunits01.zip
echo "Ready: $T"
