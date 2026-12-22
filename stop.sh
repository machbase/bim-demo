#!/usr/bin/env bash
# Only stop the two processes started from this checkout.
set -euo pipefail
cd "$(dirname "$0")"
stop_local() {
    local name=$1 file=$2 bin=$3 pid
    [ -s "$file" ] || return 0
    pid=$(cat "$file")
    [[ $pid =~ ^[1-9][0-9]*$ ]] || return 1
    if [ -d "/proc/$pid" ]; then
        if [ "$(readlink "/proc/$pid/exe")" != "$PWD/$bin" ]; then
            echo "PID $pid 의 실행 파일이 다릅니다. $name 종료를 건너뜁니다." >&2
            return 1
        fi
        kill -TERM "$pid"
        for i in {1..60}; do
            [ -d "/proc/$pid" ] || break
            sleep 1
        done
        if [ -d "/proc/$pid" ]; then
            echo "$name 종료 시간 초과" >&2
            return 1
        fi
    fi
    if [ -f "$file" ] && [ "$(cat "$file")" = "$pid" ]; then
        unlink "$file"
    fi
    echo "$name ($pid) 종료 확인"
}
status=0
stop_local Neo .cache/run/neo.pid .cache/neo/50766201477/machbase-neo-v8.7.5-snapshot-linux-amd64/machbase-neo || status=1
stop_local Ollama .cache/ollama.pid .cache/ollama/bin/ollama || status=1
exit "$status"
