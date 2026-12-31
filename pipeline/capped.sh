#!/usr/bin/env bash
# Runs a command that may not use more than so many gigabytes of memory:  pipeline/capped.sh <GB> <command> ...
# It runs in its own group, so if it is stopped, nothing else goes down with it.
set -euo pipefail
gb="$1"; shift
exec systemd-run --user --scope --quiet --collect -p "MemoryMax=${gb}G" -p MemorySwapMax=0 -- "$@"
