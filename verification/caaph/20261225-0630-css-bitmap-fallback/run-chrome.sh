#!/bin/bash
set -euo pipefail
v="$1"; exe="$(realpath "$v/chrome-headless-shell-linux64/chrome-headless-shell")"
root="$(mktemp -d "$(pwd)/chrome-run.XXXXXX")"
mkdir -p "$root"/{home,profile,config,cache,run}
chmod 700 "$root/run"
rm -f firefox162-results.json
python local-server.py >"$root/server.log" 2>&1 & server=$!
trap 'kill "$server" "${browser:-}" 2>/dev/null || true' EXIT
sleep .2
export HOME="$root/home" XDG_CONFIG_HOME="$root/config" XDG_CACHE_HOME="$root/cache" XDG_RUNTIME_DIR="$root/run"
timeout 35s "$exe" --no-sandbox --disable-dev-shm-usage --user-data-dir="$root/profile" --disable-gpu --headless http://127.0.0.1:18581/ >"$root/chrome.log" 2>&1 & browser=$!
for i in $(seq 1 30); do test -s firefox162-results.json && break; sleep 1; done
test -s firefox162-results.json
mv firefox162-results.json "chrome-$v-css.json"
