#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
root=$PWD/.cache/run
mkdir -p "$root"/{files,pref}
pkg=machbase-neo-v8.7.5-snapshot-linux-amd64
bin=.cache/neo/$pkg/machbase-neo
echo "04d47a7dcaf23131c4cd8a08ecf1088e1f9e313b05023cee8f10657b8f724457  $bin" | sha256sum -c -
exec "$bin" serve --host 127.0.0.1 --shell-port 15652 --mqtt-port 15653 --http-port 15654 --pg-wire-port -1 --mach-port 15656 \
 --data "$root/data" --pref "$root/pref" --file "$root/files" --backup-dir "$root/backups" --pid "$root/neo.pid" \
 --http-sock "$root/http.sock" --mqtt-sock "$root/mqtt.sock" --log-filename "$root/server.log" "$@"
