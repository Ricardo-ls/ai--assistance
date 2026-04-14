#!/bin/zsh
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if [ -x "../thesis/.venv/bin/python" ]; then
  PYTHON_BIN="../thesis/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
else
  PYTHON_BIN="python"
fi

echo "Starting AI Assistant..."
echo "If the default port is busy, the app will choose a free port automatically."
echo
"$PYTHON_BIN" app.py
