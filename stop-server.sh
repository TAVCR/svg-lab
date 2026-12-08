#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$APP_DIR/server.pid"
if [[ ! -s "$PID_FILE" ]]; then
  echo "SVG LAB ya estaba detenido."
  exit 0
fi
PID="$(cat "$PID_FILE")"
if [[ ! "$PID" =~ ^[0-9]+$ ]] || [[ ! -r "/proc/$PID/cmdline" ]]; then
  rm -f "$PID_FILE"
  echo "Se limpió un PID antiguo de SVG LAB."
  exit 0
fi
CMD="$(tr '\0' ' ' < "/proc/$PID/cmdline")"
if [[ "$CMD" != *"uvicorn app:app"* || "$CMD" != *"$APP_DIR"* ]]; then
  rm -f "$PID_FILE"
  echo "No detuve el proceso: el PID ya pertenece a otra aplicación."
  exit 1
fi
kill "$PID"
for _ in $(seq 1 20); do
  if ! kill -0 "$PID" 2>/dev/null; then
    rm -f "$PID_FILE"
    echo "SVG LAB detenido."
    exit 0
  fi
  sleep 0.5
done
kill -TERM "$PID" 2>/dev/null || true
rm -f "$PID_FILE"
echo "SVG LAB detenido."