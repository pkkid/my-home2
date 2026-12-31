#!/usr/bin/env bash
# test-gate.sh <GB> <lock> command ...   used by test.mjs. Starts the command once so much memory is free, one page at a time, and gives it 12 seconds to grow.
need=$1 gate=$2; shift 2; exec 9>"$gate"; flock 9
free() { awk '/MemAvailable/ { print int($2 / 1000000) }' /proc/meminfo; }
[ "$(free)" -ge "$need" ] || echo "GATE wait" >&2; until [ "$(free)" -ge "$need" ]; do sleep 2; done
echo "GATE go" >&2; (sleep 12) & exec 9>&-; exec "$@"
