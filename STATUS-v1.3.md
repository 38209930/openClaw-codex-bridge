# Status v1.3: photo -> LivePortrait -> LatentSync

## Summary

v1.3 seals the first Windows-only runnable chain for a photo-based talking-head sample:

```text
song.png -> LivePortrait base video -> LatentSync 10 steps -> presenter.mp4
```

This version proves the local Windows/WSL pipeline can generate an 8 second sample with cloned voice audio and improved lip sync. It is a process-ready milestone, not a final quality milestone.

## Inputs

- Source photo: `D:\aiwork\ai_studio_temp\song.png`
- Reference/driving video: `D:\aiwork\ai_studio_temp\latentsync_manual_test\source_video.mp4`
- Target voice audio: `D:\aiwork\ai_studio_temp\latentsync_manual_test\voice.wav`
- 8 second prepared audio: `D:\aiwork\ai_studio_temp\photo_latentsync_10steps\work\voice_8s.wav`

## Outputs

- LivePortrait base video: `D:\aiwork\ai_studio_temp\photo_latentsync_10steps\work\liveportrait_base.mp4`
- Final v1.3 sample: `D:\aiwork\ai_studio_temp\photo_latentsync_10steps\presenter.mp4`

`presenter.mp4` validation:

```text
duration=8.080000
video=h264, 842x1264, 25fps
audio=aac, 16000Hz, mono
size=506443 bytes
```

## Runtime Notes

- LivePortrait runtime was about 78 seconds for the 8 second base video.
- LatentSync runtime was about 115 seconds for 10 inference steps.
- The full interactive experiment took roughly 8 minutes wall-clock including checks, copies, and command handoff.
- LatentSync used local model files only:
  - VAE: `D:\aiwork\LatentSync\checkpoints\sd-vae-ft-mse`
  - InsightFace buffalo_l: `D:\aiwork\LatentSync\checkpoints\auxiliary\models\buffalo_l`
  - UNet checkpoint: `D:\aiwork\LatentSync\checkpoints\latentsync_unet.pt`

## Result

- The person identity is close enough to `song.png`.
- LatentSync improves mouth movement compared with the LivePortrait base video.
- Audio is present and aligned well enough for the current sample.
- Main remaining quality issue: the base video is stiff, with limited facial expression and unnatural dynamics.

## Experimental Scripts

The `codex_*.sh` and `codex_*.py` files in this repository are retained as experiment helper scripts for v1.3 reproduction and diagnostics. They are not final production scripts.

Important helpers:

- `codex_photo_latentsync_run.sh`: runs the v1.3 LatentSync pass using `liveportrait_base.mp4`.
- `codex_latentsync_local_vae_launcher.py`: redirects LatentSync's hard-coded VAE load to the local VAE directory.
- `codex_check_downloads.sh`: verifies local buffalo_l and VAE files and checks for leftover related processes.
- `codex_latentsync_prepare.sh` / `codex_latentsync_run.sh`: earlier manual LatentSync smoke-test helpers.

## Next Direction: v1.4

v1.4 should validate the InfiniteTalk/WanVideo ComfyUI route because v1.3's bottleneck is now base-video naturalness, not lip sync.

Planned v1.4 input/output:

- Source photo: `D:\aiwork\ai_studio_temp\song.png`
- Audio: `D:\aiwork\ai_studio_temp\photo_latentsync_10steps\work\voice_8s.wav`
- Workflow copy: `D:\aiwork\ai_studio_temp\infinitetalk_8s_test\workflow_v1.4.json`
- Goal: an 8 second sample with more natural expression and head/body dynamics.

The original InfiniteTalk workflow remains unchanged at:

```text
D:\aiwork\infinitetalk工作流\音频+图片数字人.json
```
