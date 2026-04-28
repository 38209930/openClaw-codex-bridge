# Status v1.4j: InfiniteTalk Q4 usable talking-video pipeline

## Summary

v1.4j seals the first acceptable Windows-only InfiniteTalk route for a photo/person image plus cloned speech audio:

```text
script -> IndexTTS2 voice clone audio -> InfiniteTalk Q4 video -> first-frame fix -> final mp4
```

This version is an acceptable quality baseline. It is not the final speed or image-quality ceiling, but it is the correct production direction discovered so far.

## Inputs

- Source image: `D:\aiwork\ai_studio_temp\song02.jpg`
- Full generated speech audio: `D:\aiwork\ai_studio_temp\indextts2_newtext_test\voice_model_selection.wav`
- 8 second test audio: `D:\aiwork\ComfyUI_windows_portable\ComfyUI\input\infinitetalk_q8_song02_short\voice_model_selection_8s.wav`
- Reference voice used by IndexTTS2: `D:\aiwork\ai_studio_temp\latentsync_manual_test\voice.wav`

The full test script was:

```text
大模型怎么选？
如果你要做一个完整项目，从设计到上线或者后端编程：选GPT。
如果你要读懂和改造一个复杂老系统：选Claude。
前端，UI还原我也推荐用claude。
如果你更偏前端、UI设计、或者多模态输入——选Gemini。
其实最好是：三个一起用，各取所长。
关注我，带你把AI真正用到生产力里。
```

## Correct Route

### 1. Generate speech first

Use IndexTTS2 to synthesize the target copy with the reference voice. InfiniteTalk does not make a person say arbitrary text by itself; it follows the audio.

Known working audio output:

```text
D:\aiwork\ai_studio_temp\indextts2_newtext_test\voice_model_selection.wav
duration=29.599093
audio=pcm_s16le, 22050Hz, mono
```

If IndexTTS2 fails on startup with `UnicodeEncodeError`, start it with:

```powershell
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONUTF8='1'
```

### 2. Use InfiniteTalk Q4 GGUF for video

Use the stable ComfyUI/WanVideoWrapper route:

- ComfyUI root: `D:\aiwork\ComfyUI_windows_portable`
- Active node: `D:\aiwork\ComfyUI_windows_portable\ComfyUI\custom_nodes\ComfyUI-WanVideoWrapper`
- Base model: `D:\aiwork\ComfyUI_windows_portable\ComfyUI\models\diffusion_models\wan2.1-i2v-14b-480p-Q4_K_S.gguf`
- InfiniteTalk model: `D:\aiwork\ComfyUI_windows_portable\ComfyUI\models\diffusion_models\Wan2_1-InfiniteTalk_Single_Q6_K.gguf`
- VAE: `D:\aiwork\ComfyUI_windows_portable\ComfyUI\models\vae\wan_2.1_vae.safetensors`
- T5 encoder: `D:\aiwork\ComfyUI_windows_portable\ComfyUI\models\text_encoders\umt5-xxl-enc-fp8_e4m3fn.safetensors`
- CLIP vision: `clip_vision_h.safetensors`
- LoRA: `Wan21_I2V_14B_lightx2v_cfg_step_distill_lora_rank64.safetensors`

Known working v1.4j parameters:

```text
model=wan2.1-i2v-14b-480p-Q4_K_S.gguf
steps=6
audio_scale=0.75
motion_frame=6
frame_window_size=81
blocks_to_swap=24
width=480
height=832
fps=25
num_frames=200 for 8 seconds
scheduler=dpm++_sde
cfg=1.0
shift=11.0
```

### 3. Fix the first frame after generation

The usable InfiniteTalk output can have a corrupted frame 0 while later frames are clean. This affects thumbnails and the first visible frame, not the whole video.

Known fix: replace the first 5 frames with a clean frame from about `0.2s`, preserving audio.

Example command pattern:

```powershell
$in='input.mp4'
$out='output_fixed.mp4'
$rep='replacement_0_2s.png'
ffmpeg -y -ss 00:00:00.2 -i $in -frames:v 1 $rep
ffmpeg -y -i $in -i $rep -filter_complex "[0:v][1:v]overlay=enable='lt(n,5)'[v]" -map "[v]" -map 0:a? -c:v libx264 -pix_fmt yuv420p -crf 19 -preset medium -c:a copy -movflags +faststart $out
```

## Sealed Outputs

### Quality baseline: steps=8

```text
D:\aiwork\ComfyUI_windows_portable\ComfyUI\output\InfiniteTalk_song02_q4_steps8_8s_v1_4i_fixed.mp4
duration=8.000000
video=h264, 480x832, 25fps
audio=aac, 22050Hz, mono
runtime=14.14 minutes
```

### Preferred speed baseline: steps=6

```text
D:\aiwork\ComfyUI_windows_portable\ComfyUI\output\InfiniteTalk_song02_q4_steps6_8s_v1_4j_fixed.mp4
duration=8.000000
video=h264, 480x832, 25fps
audio=aac, 22050Hz, mono
runtime=11.16 minutes
```

Result: `steps=6 + first-frame fix` is the current preferred baseline if visual quality is close enough to `steps=8`. It improves runtime by about 21% on the 8 second sample.

## Environment That Must Be Preserved

The working Windows environment is persistent under the ComfyUI portable folder:

- Python embedded: `D:\aiwork\ComfyUI_windows_portable\python_embeded`
- Required dev lib: `D:\aiwork\ComfyUI_windows_portable\python_embeded\libs\python312.lib`
- Python include files copied/synced from official Python 3.12.10
- Triton installed in embedded Python: `triton-windows 3.4.0.post20`
- Torch verified previously: `torch 2.8.0+cu128`
- GPU: `NVIDIA GeForce RTX 5070 Ti`, 16GB VRAM

Restarting ComfyUI or clearing runtime caches does not remove these files. First run after restart may be slower due to compile/load caches.

## Pitfalls To Avoid

- Do not go back to the Mac bridge or AI Studio integration for this sealed route.
- Do not use LivePortrait as the main quality route. It proved the lip-sync chain, but the base video was stiff and low-expression.
- Do not expect InfiniteTalk to read text directly. It needs a speech audio file; TTS must happen first.
- Do not assume `Q8` is automatically better in this Windows setup. `wan2.1-i2v-14b-480p-Q8_0.gguf` loaded but repeatedly stalled after RoPE initialization and did not enter GPU sampling.
- Do not mix a safetensors main model with a GGUF InfiniteTalk model. WanVideoWrapper raises: `Multitalk/InfiniteTalk model is a GGUF model, main model also has to be a GGUF model.`
- Do not rely on the safetensors FP8 pair yet. `wan2.1_i2v_480p_14B_fp8_e4m3fn.safetensors` plus `WanVideo_2_1_Multitalk_14B_fp8_e4m3fn.safetensors` did not produce a usable sample in this environment; it stalled before sampling.
- Do not use `frame_window_size=121` as a speed optimization. It reduced the number of windows but made the 8 second job slower overall.
- Do not judge the whole output by frame 0. A bad first frame can be fixed cheaply in post.
- Do not treat missing `skimage`, `webcolors`, or `onnxruntime` warnings from unrelated ComfyUI node packs as blockers for this InfiniteTalk route unless the specific workflow uses those nodes.
- Do not adopt per-frame image generation as the main talking-head route. It may work for B-roll or storyboard clips, but it is a poor fit for continuous mouth motion, identity stability, and frame-to-frame consistency.

## Rebuild Checklist After System Reinstall

1. Restore `D:\aiwork\ComfyUI_windows_portable` with the same embedded Python, custom nodes, and model folders.
2. Verify `python312.lib` exists at `D:\aiwork\ComfyUI_windows_portable\python_embeded\libs\python312.lib`.
3. Verify embedded Python can import Triton and Torch.
4. Verify WanVideoWrapper is present only once under `ComfyUI\custom_nodes`.
5. Verify required model files exist in the paths listed above.
6. Start ComfyUI with:

```powershell
cd D:\aiwork\ComfyUI_windows_portable
.\python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build
```

7. Start IndexTTS2 with UTF-8 environment variables if needed.
8. Generate speech audio from the target script.
9. Run InfiniteTalk Q4 with the v1.4j parameters.
10. Apply first-frame fix to the final video.

## Next Exploration

- Test `steps=5` as a faster candidate.
- Test TeaCache or MagCache only as an explicit experimental branch because they may introduce new artifacts.
- Consider Qwen Image or Flux/Kontext for B-roll/image inserts, not as the main mouth-speaking video engine.
- Consider a post-generation video repair/upscale route for better 480p visual quality.
