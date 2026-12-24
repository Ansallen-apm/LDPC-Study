#!/bin/bash
cd "$(dirname "$0")/.."; while pgrep -f scripts/queue.sh >/dev/null; do sleep 5; done; scripts/run_c4b.sh
