#!/usr/bin/env bash
set -eu
pid=$(cat .cache/ollama.pid)
test "$(readlink /proc/"$pid"/exe)" = "$PWD/.cache/ollama/bin/ollama"
trap 'bash start-models.sh' EXIT
kill -TERM "$pid"
sleep 2
.cache/venv/bin/python - <<'PY'
from checks.clinic import call
call('ask','1층과 2층 중 면적당 전력이 가장 높은 공간은?',503)
assert len(call('space/0ClPCUC7jCQRnj1dhupHs7')['series'])==4
assert len(call('equip/AHU-02/impact')['rooms'])==81
assert len(call('rules/night')['alerts'])==2
print('D 503 · A B C remain operational')
PY
