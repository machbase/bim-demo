#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
cli() { .cache/neo/50766201477/machbase-neo-v8.7.5-snapshot-linux-amd64/machbase-neo shell -server http://127.0.0.1:16654 -user sys -password "${BEMS_DB_PASSWORD:?}" servicectl "$@"; }
dest=.cache/run/files/bim-demo
mkdir -p "$dest/data"
cp -r jsh web sql config tql "$dest/"
cp web/index.html "$dest/web/demo.html"
cp .cache/node_modules/three/build/three.module.min.js "$dest/web/"
cp .cache/node_modules/three/LICENSE "$dest/web/THREE-LICENSE.txt"
cp .cache/data/tree.json "$dest/data/"
mkdir -p "$dest/web/download"
realpath "$dest/web/download" > "$dest/data/outdir"
cp .cache/data/{graph,dataset,space_layout}.json "$dest/data/"
if cli status |grep -qw bems; then
    cli stop bems
    sleep 1
    cli start bems
else
    cli install --name bems --executable /work/bim-demo/jsh/service.js --working-dir /work/bim-demo --enable
fi
sleep 1
cli status bems
curl -sS http://127.0.0.1:16654/web/services/bems/api/health
.cache/venv/bin/python loader/dashboard.py
