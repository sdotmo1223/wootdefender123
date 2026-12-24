#!/bin/bash
# Start the card filter UI on this computer: http://127.0.0.1:8765/
# Usage: bash wootdefender123/mod/flip-all/card_ui/start.sh [--port 8765] [--no-browser]
set -e
export PATH="/c/Users/sdotm/AppData/Local/Android/Sdk/platform-tools:$PATH"
HERE="$(cd "$(dirname "$0")" && pwd)"
if command -v python >/dev/null 2>&1; then
  exec python "$HERE/server.py" "$@"
else
  exec py -3 "$HERE/server.py" "$@"
fi
