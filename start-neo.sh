#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
root=$PWD/.cache/run
mkdir -p "$root"/{files,pref}
pkg=machbase-neo-v8.7.5-snapshot-linux-amd64
bin=.cache/neo/50766201477/$pkg/machbase-neo
echo "6da4bdbff1d8778364aeb8ca997d4fcfcf18f0856431599fbe0296e25649d72c  $bin" | sha256sum -c -
"$bin" version
exec "$bin" serve --host 127.0.0.1 --shell-port 16652 --mqtt-port 16653 --http-port 16654 --pg-wire-port -1 --mach-port 16656 \
 --data "$root/data" --pref "$root/pref" --file "$root/files" --backup-dir "$root/backups" --pid "$root/neo.pid" \
 --http-sock "$root/http.sock" --mqtt-sock "$root/mqtt.sock" --log-filename "$root/server.log" "$@"
