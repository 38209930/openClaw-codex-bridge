#!/usr/bin/env bash
set -euo pipefail

cd /mnt/d/aiwork/LatentSync

FFMPEG_BIN="$(command -v ffmpeg || /home/song/.venvs/latentsync/bin/python /mnt/e/Documents/New\ project/codex_ffmpeg_check.py)"

mkdir -p /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work

"$FFMPEG_BIN" -hide_banner -y \
  -i /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/source_video.mp4 \
  -t 8 \
  -an \
  -vf "fps=25,scale=720:-2" \
  -c:v libx264 \
  -pix_fmt yuv420p \
  /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/input_video.mp4

"$FFMPEG_BIN" -hide_banner -y \
  -i /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/voice.wav \
  -t 8 \
  -ac 1 \
  -ar 16000 \
  /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/input_audio.wav

ls -lh /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/input_video.mp4 /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/input_audio.wav
