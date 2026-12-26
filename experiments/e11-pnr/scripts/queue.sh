#!/bin/bash
# waits for a running pnr.py, then continues with units.sh
while pgrep -f "scripts/pnr.py" >/dev/null; do sleep 3; done; exec "$(dirname "$0")/units.sh" "$@"
