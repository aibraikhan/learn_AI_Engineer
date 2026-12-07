#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_UVICORN="$BACKEND_DIR/.venv/bin/uvicorn"

if [[ ! -x "$VENV_UVICORN" ]]; then
  echo "❌ Не найден backend/.venv/bin/uvicorn. Сначала создайте venv и установите зависимости:"
  echo "   python3 -m venv \"$BACKEND_DIR/.venv\""
  echo "   \"$BACKEND_DIR/.venv/bin/pip\" install -r \"$BACKEND_DIR/requirements.txt\""
  exit 1
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  echo "📦 Устанавливаем frontend зависимости..."
  (cd "$FRONTEND_DIR" && npm install)
fi

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  echo ""
  echo "🛑 Останавливаем AI Engineer Forge 2027..."
  if [[ -n "$FRONTEND_PID" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill "$FRONTEND_PID" 2>/dev/null || true
  fi
  if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
  wait 2>/dev/null || true
}

trap cleanup EXIT INT TERM

echo "🚀 Запускаем Backend API на http://127.0.0.1:8000 ..."
(
  cd "$BACKEND_DIR"
  exec "$VENV_UVICORN" app.main:app --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!

echo "🎨 Запускаем Frontend Studio на http://127.0.0.1:5173 ..."
(
  cd "$FRONTEND_DIR"
  exec npm run dev -- --port 5173
) &
FRONTEND_PID=$!

echo "✅ AI Engineer Forge 2027 запущен!"
echo "   👉 UI:  http://127.0.0.1:5173"
echo "   👉 API: http://127.0.0.1:8000/docs"
echo "   Нажмите Ctrl+C для остановки."

wait
