#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${SVG_LAB_PYTHON:-/root/unlimited-svg/.venv-svg-hf/bin/python}"
PORT="${SVG_LAB_PORT:-8765}"
PID_FILE="$APP_DIR/server.pid"
LOG_FILE="$APP_DIR/logs/server.log"
URL="http://127.0.0.1:$PORT/api/health"
mkdir -p "$APP_DIR/logs" "$APP_DIR/data/jobs"

if curl -fsS "$URL" >/dev/null 2>&1; then
  echo "SVG LAB ya está activo en http://127.0.0.1:$PORT/"
  exit 0
fi

if [[ -s "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  SERVER_PID="$(cat "$PID_FILE")"
else
  nohup env \
    HF_HOME="${SVG_LAB_HF_HOME:-/mnt/k/LOCAL IA MODELS/Unlimited-SVG/huggingface}" \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    PYTHONUNBUFFERED=1 \
    "$PYTHON" -m uvicorn app:app --app-dir "$APP_DIR" --host 127.0.0.1 \
      --port "$PORT" --workers 1 --log-level warning \
      >>"$LOG_FILE" 2>&1 </dev/null &
  SERVER_PID=$!
  printf '%s\n' "$SERVER_PID" > "$PID_FILE"
fi

for _ in $(seq 1 60); do
  if curl -fsS "$URL" >/dev/null 2>&1; then
    echo "SVG LAB está listo en http://127.0.0.1:$PORT/"
    exit 0
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "No se pudo iniciar SVG LAB. Revisa: $LOG_FILE" >&2
    tail -n 30 "$LOG_FILE" >&2 || true
    exit 1
  fi
  sleep 1
done

echo "SVG LAB no respondió dentro de 60 segundos. Revisa: $LOG_FILE" >&2
exit 1