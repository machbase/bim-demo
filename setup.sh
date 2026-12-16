#!/usr/bin/env bash
# First installation in an empty project directory. Never reuse another running instance.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
: "${BEMS_DB_PASSWORD:?Neo SYS password is required}"
mkdir -p .cache/neo
pkg=machbase-neo-v8.7.5-snapshot-linux-amd64
if [ ! -f ".cache/neo/$pkg.zip" ]; then
  gh release download neo-linux-x64-49454285161 --repo machbase/bim-demo --pattern "$pkg.zip" --dir .cache/neo
fi
echo "5afe236b2e15d23d51231371b714ff36125f7f2811173b7212ee634c5cb50834  .cache/neo/$pkg.zip" | sha256sum -c -
unzip -qn ".cache/neo/$pkg.zip" -d .cache/neo
python3 -m venv .cache/venv
source .cache/venv/bin/activate
pip install -r requirements.txt
npm install --prefix .cache three@0.170.0
bash loader/download.sh
bash start-models.sh
if [ ! -f .cache/run/neo.pid ] || ! kill -0 "$(cat .cache/run/neo.pid)" 2>/dev/null; then
  bash start-neo.sh -d
fi
for i in {1..30}; do
  if curl -sS http://127.0.0.1:15654/ >/dev/null 2>&1; then break; fi
  sleep 1
done
if [ ! -s .cache/run/token-output ]; then
  ".cache/neo/$pkg/machbase-neo" shell -server http://127.0.0.1:15654 -user sys -password "${BEMS_DB_PASSWORD:?}" token gen bems-local > .cache/run/token-output
fi
python loader/extract_ifc.py
python loader/map_points.py
python loader/prepare_b59.py
python loader/load.py
python loader/annual.py
bash deploy.sh
