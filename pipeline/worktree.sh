#!/usr/bin/env bash
# Prepares a git worktree for work beside others: ./pipeline/worktree.sh   (run inside the worktree)
# It gets its own copy of build/, which costs no space on btrfs, so that nobody overwrites another one's rooms or light.
# Shared with the main folder: the tools, the references (read only), and the locks for the GPU, the browser, and heavy jobs.
set -euo pipefail
cd "$(dirname "$0")/.."; here=$PWD; main=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
[ "$here" != "$main" ] || { echo "This is the main folder."; exit 1; }
for d in .tools reference; do [ -e "$d" ] || ln -s "$main/$d" "$d"; done
if [ -L build ]; then rm build; fi; mkdir -p build
for d in "$main"/build/*; do n=$(basename "$d"); case $n in tmp|online|publish|lean-shots|edges|frames|review|*.lock) continue;; esac; [ -e "build/$n" ] || cp -a --reflink=always "$d" "build/$n"; done
mkdir -p build/tmp; for l in gpu browser heavy; do touch "$main/build/$l.lock"; ln -sfn "$main/build/$l.lock" "build/$l.lock"; done
[ -e build/frames ] || ln -s "$main/build/frames" build/frames
[ -e web/node_modules ] || cp -a --reflink=always "$main/web/node_modules" web/node_modules
mkdir -p web/public; for n in data:pack blockout:blockout; do ln -sfn "../../build/${n#*:}" "web/public/${n%:*}"; done
echo "ready: $here"
