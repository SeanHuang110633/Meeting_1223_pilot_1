#!/bin/sh
set -eu

TASK_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
mkdir -p "$TASK_ROOT/setup_check"

if ! curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
    nohup ollama serve >"$TASK_ROOT/setup_check/server.log" 2>&1 </dev/null &
    attempt=0
    until curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1; do
        attempt=$((attempt + 1))
        if [ "$attempt" -ge 30 ]; then
            echo "Ollama did not start. See setup_check/server.log." >&2
            exit 1
        fi
        sleep 1
    done
fi

ollama pull gemma3:4b
python3 "$TASK_ROOT/tools/smoke_local_model.py"
