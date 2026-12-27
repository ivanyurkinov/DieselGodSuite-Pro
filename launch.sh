#!/usr/bin/env bash
export GEMINI_API_KEY="${GEMINI_API_KEY:-}"
export QT_QPA_PLATFORMTHEME=gtk3
cd "$HOME/DieselGodSuite" || exit 1

if [ -x "$HOME/can-env/bin/python3" ]; then
    PYTHON="$HOME/can-env/bin/python3"
elif [ -x "/home/ivan/can-env/bin/python3" ]; then
    PYTHON="/home/ivan/can-env/bin/python3"
else
    PYTHON="python3"
fi

exec "$PYTHON" app.py > "$HOME/DieselGodSuite/crash.log" 2>&1
