#!/usr/bin/env bash
set -euo pipefail

ps -eo pid,cmd | awk '/codex_latentsync_local_vae_launcher.py/ && !/awk/ {print $1}' | xargs -r kill
ps -eo pid,cmd | awk '/codex_latentsync_run.sh/ && !/awk/ {print $1}' | xargs -r kill
