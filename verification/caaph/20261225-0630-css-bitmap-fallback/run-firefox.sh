#!/bin/bash
set -euo pipefail
exe="$(realpath "$1")"
root="$(mktemp -d "$(pwd)/ff-run.XXXXXX")"
mkdir -p "$root"/{config,cache,data,state,run,profile,home}
chmod 700 "$root/run"
rm -f firefox162-results.json
python local-server.py >"$root/server.log" 2>&1 & server=$!
trap 'kill "$server" "${ff:-}" 2>/dev/null || true' EXIT
sleep .2
export HOME="$root/home" XDG_CONFIG_HOME="$root/config" XDG_CACHE_HOME="$root/cache" XDG_DATA_HOME="$root/data" XDG_STATE_HOME="$root/state" XDG_RUNTIME_DIR="$root/run"
timeout 35s "$exe" -headless -no-remote -profile "$root/profile" http://127.0.0.1:18581/ >"$root/firefox.log" 2>&1 & ff=$!
for i in $(seq 1 30); do test -s firefox162-results.json && break; sleep 1; done
test -s firefox162-results.json
