#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="python3"
export PYTHONPATH="$APP_DIR/.python-packages:$APP_DIR${PYTHONPATH:+:$PYTHONPATH}"

cd "$APP_DIR"
exec "$PYTHON_BIN" run_gui.py >> "$APP_DIR/ai-assistant-gui.log" 2>&1
