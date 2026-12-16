#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.cache"
export OLLAMA_HOST=127.0.0.1:21434 OLLAMA_MODELS="$PWD/models" HOME="$PWD/ollama"
if [ ! -x ollama/bin/ollama ]; then
  mkdir -p ollama
  curl -fsSL --retry 3 https://github.com/ollama/ollama/releases/download/v0.9.6/ollama-linux-amd64.tgz |
    tar -xz -C ollama --exclude='*cuda*' --exclude='*rocm*'
fi
if ! curl -fsS "http://$OLLAMA_HOST/api/version" >/dev/null 2>&1; then
  setsid ollama/bin/ollama serve >ollama.log 2>&1 </dev/null &
  echo "$!" >ollama.pid
  for i in {1..30}; do
    if curl -fsS "http://$OLLAMA_HOST/api/version" >/dev/null 2>&1; then break; fi
    sleep 1
  done
fi
for model in bge-m3 qwen2.5:1.5b; do
  ollama/bin/ollama show "$model" >/dev/null 2>&1 || ollama/bin/ollama pull "$model"
done
ollama/bin/ollama list
