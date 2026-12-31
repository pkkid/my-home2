#!/usr/bin/env bash
# Runs a Blender job in one of a few places, so that many agents can build at once without filling the memory:  pipeline/slot.sh <command> ...
# PLACES says how many there are. A job waits until one is free and the computer has 7 GB to spare.
set -euo pipefail
mkdir -p build/slots; n="${PLACES:-4}"
if [ -n "${IN_SLOT:-}" ]; then exec "$@"; fi
while true; do
  for i in $(seq 1 "$n"); do
    exec 8>"build/slots/$i"
    if flock -n 8; then
      free=$(awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo)
      if [ "$free" -ge 7 ]; then IN_SLOT=1 "$@"; exit $?; fi
      flock -u 8
    fi
  done
  sleep 2
done
