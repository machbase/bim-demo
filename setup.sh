#!/usr/bin/env bash
# First installation in an empty project directory. Never reuse another running instance.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
: "${BEMS_DB_PASSWORD:?Neo SYS password is required}"
mkdir -p .cache/neo/50766201477
pkg=machbase-neo-v8.7.5-snapshot-linux-amd64
if [ ! -f ".cache/neo/50766201477/$pkg.zip" ]; then
  gh run download 50766201477 --repo machbase/neo-server --name machbase-neo-snapshot-linux-x64 --dir .cache/neo/50766201477 ||
    gh release download neo-linux-x64-50766201477 --repo machbase/bim-demo --pattern "$pkg.zip" --dir .cache/neo/50766201477
fi
echo "a82e7ee9d5f45d79e53ae21f563809f82bf13d7b66ca5f4530cff963cf263784  .cache/neo/50766201477/$pkg.zip" | sha256sum -c -
unzip -qn ".cache/neo/50766201477/$pkg.zip" -d .cache/neo/50766201477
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
  if curl -sS http://127.0.0.1:16654/ >/dev/null 2>&1; then break; fi
  sleep 1
done
if [ ! -s .cache/run/token-output ]; then
  ".cache/neo/50766201477/$pkg/machbase-neo" shell -server http://127.0.0.1:16654 -user sys -password "${BEMS_DB_PASSWORD:?}" token gen bems-local > .cache/run/token-output
fi
python loader/extract_ifc.py
python loader/map_points.py
python loader/prepare_b59.py
python loader/load.py
python loader/annual.py
bash deploy.sh
