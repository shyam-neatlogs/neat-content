---
name: enhance-audio
description: Make speech sound studio-clean: denoise, de-ess, EQ, compress, normalise to -14 LUFS. Use when the voice sounds thin, noisy, uneven or quiet.
---

# /enhance-audio

1. `/remove-noise` first if there is background noise.
2. ffmpeg chain: `highpass=f=80, afftdn=nf=-25 (light), equalizer=f=3000:t=q:w=1:g=2, acompressor=threshold=-18dB:ratio=3:attack=10:release=200, deesser, loudnorm=I=-14:TP=-1.5:LRA=11`.
3. Measure before/after with pyloudnorm; report LUFS and peak.

## Studio defaults (shared by all media commands)
- Python media env: `~/claude-media/venv/bin/python` (faster-whisper, demucs, DeepFilterNet `df`, mediapipe, opencv, scenedetect, moviepy 2, librosa, pyloudnorm, pillow). CLIs in `~/claude-media/venv/bin/`: `auto-editor`, `scenedetect`, `demucs`, `yt-dlp`. Sound effects: `earshot` (base install; its listen/describe features need torch 2.6 and are unavailable on this Intel Mac).
- ffmpeg: `~/.local/bin/ffmpeg` (7.1, libass, x264/x265, `h264_videotoolbox`). If `ffprobe` is missing, read stream info with `ffmpeg -hide_banner -i FILE` instead and say so.
- Engines: HyperFrames (`/hyperframes`, HTML + GSAP, CLI pinned 0.10.31) or Remotion (`remotion-*` skills) for motion graphics; plain ffmpeg/moviepy for cut-and-caption jobs. Pick one per project.
- Voices (ElevenLabs, key in `~/.elevenlabs_env`): see the reel-voices memory. Other keys go in `~/claude-media/keys/keys.env` (PEXELS_API_KEY, PIXABAY_API_KEY). Never print keys or ask for them in chat.
- Reel export: 1080x1920, 9:16, H.264 High (libx264, CRF 17-18, `-pix_fmt yuv420p`, bt709 tv range), 30 fps, AAC 48 kHz stereo 192k, `-movflags +faststart`, loudness -14 LUFS / -1.5 dBTP. Use `h264_videotoolbox` only for quick previews.
- Telugu/Hindi text renders with "Kohinoor Telugu" / "Kohinoor Devanagari" (macOS system fonts). Keep text inside the Reel safe zone: y 230-1440, right 230 px clear.
- Look professional: motivated cuts on speech beats, J/L cuts, no idle wobble, captions as an overlay, one accent colour, real proof on screen. Never invent numbers.
- Never publish, post, DM, buy, or spend API credits beyond the task without the user's explicit yes. Disclose AI-generated people/voices with Instagram's AI label.
- Work in a project folder: `raw/`, `work/`, `exports/`. Finish every render with `/video-qa`.
