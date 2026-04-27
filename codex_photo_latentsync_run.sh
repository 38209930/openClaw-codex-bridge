#!/usr/bin/env bash
set -euo pipefail

cd /mnt/d/aiwork/LatentSync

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
  --video_path /mnt/d/aiwork/ai_studio_temp/photo_latentsync_10steps/work/liveportrait_base.mp4 \
  --audio_path /mnt/d/aiwork/ai_studio_temp/photo_latentsync_10steps/work/voice_8s.wav \
  --video_out_path /mnt/d/aiwork/ai_studio_temp/photo_latentsync_10steps/presenter.mp4 \
  --temp_dir /tmp/photo_latentsync_10steps/temp
