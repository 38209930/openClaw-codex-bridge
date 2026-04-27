#!/usr/bin/env bash
set -euo pipefail

LOG=/mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/latentsync_run.log
PIDFILE=/mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/latentsync_run.pid

mkdir -p /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work
rm -f "$LOG" "$PIDFILE"

nohup bash '/mnt/e/Documents/New project/codex_latentsync_run.sh' >"$LOG" 2>&1 &
echo $! >"$PIDFILE"
echo "started pid $(cat "$PIDFILE")"
