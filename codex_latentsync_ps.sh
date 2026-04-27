#!/usr/bin/env bash
set -euo pipefail

ps -eo pid,ppid,etime,cmd | grep -E 'LatentSync|scripts\.inference|codex_latentsync|python|ffmpeg' | grep -v grep || true
