#!/usr/bin/env bash
# Draws materials/<id>/sheet.svg into color.jpg:  assets/closet-kit/sheet.sh <id> <pixels>
set -euo pipefail
cd "$(dirname "$0")/../../materials/$1"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
google-chrome --headless=new --user-data-dir="$t/p" --no-first-run --disable-extensions --hide-scrollbars --force-color-profile=srgb --default-background-color=ffffffff --window-size="$2,$2" --screenshot="$t/s.png" "file://$PWD/sheet.svg" >/dev/null 2>&1
magick "$t/s.png" -strip -crop "$2x$2+0+0" +repage -quality 93 -sampling-factor 4:4:4 color.jpg; magick identify color.jpg
