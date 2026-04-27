#!/usr/bin/env bash
set -euo pipefail

echo "== matching processes =="
ps -eo pid,ppid,etime,cmd | grep -E 'buffalo_l|insightface|curl|wget|codex_latentsync|scripts\.inference|LatentSync' | grep -v grep || true

echo "== buffalo files =="
find /mnt/d/aiwork/LatentSync/checkpoints/auxiliary -maxdepth 5 -type f -printf '%p\t%s bytes\t%TY-%Tm-%Td %TH:%TM:%TS\n' 2>/dev/null | sort || true

echo "== local vae =="
find /mnt/d/aiwork/LatentSync/checkpoints/sd-vae-ft-mse -maxdepth 1 -type f -printf '%p\t%s bytes\n' 2>/dev/null | sort || true
