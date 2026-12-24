#!/bin/bash
cd "$(dirname "$0")/.."; while pgrep -f scripts/queue2.sh >/dev/null; do sleep 5; done; scripts/run_orth.sh
