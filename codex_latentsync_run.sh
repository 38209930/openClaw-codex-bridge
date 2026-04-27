#!/usr/bin/env bash
set -euo pipefail

cd /mnt/d/aiwork/LatentSync

FFMPEG_BIN="$(command -v ffmpeg || /home/song/.venvs/latentsync/bin/python /mnt/e/Documents/New\ project/codex_ffmpeg_check.py)"
mkdir -p /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/bin /tmp/latentsync_manual_test
ln -sf "$FFMPEG_BIN" /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/bin/ffmpeg

export PATH="/mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/bin:$PATH"
export NO_ALBUMENTATIONS_UPDATE=1
export PYTHONUNBUFFERED=1
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export DIFFUSERS_OFFLINE=1
export LATENTSYNC_LOCAL_VAE=/mnt/d/aiwork/LatentSync/checkpoints/sd-vae-ft-mse

env PYTHONPATH=/mnt/d/aiwork/LatentSync /home/song/.venvs/latentsync/bin/python -u /mnt/e/Documents/New\ project/codex_latentsync_local_vae_launcher.py \
  --unet_config_path configs/unet/stage2.yaml \
  --inference_ckpt_path checkpoints/latentsync_unet.pt \
  --inference_steps 10 \
  --guidance_scale 1.5 \
  --video_path /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/input_video.mp4 \
  --audio_path /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/work/input_audio.wav \
  --video_out_path /mnt/d/aiwork/ai_studio_temp/latentsync_manual_test/presenter.mp4 \
  --temp_dir /tmp/latentsync_manual_test/temp
