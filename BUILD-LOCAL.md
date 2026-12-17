# Town Story Engine — local build on Luna's VM (2026-12-14)

Source: Google Drive ZIP shared by Azhar (950 files, 163 MB extracted), extracted to
`~/workspace/town-story-engine/`. Original ZIP kept at `~/workspace/drive-import/download.bin`.

## How to run (always from this folder, always with the venv python)

```
cd ~/workspace/town-story-engine
.venv/bin/python setup_check.py        # health check
.venv/bin/python make_video.py demo    # test video -> bounce/clips/demo/out.mp4
.venv/bin/python make_video.py cast
.venv/bin/python make_video.py new <name> --text "In this town, ..."
.venv/bin/python make_video.py voice <name> --target 45
.venv/bin/python make_video.py check <name>
.venv/bin/python make_video.py preview <name>
.venv/bin/python make_video.py final <name>   # 1080x1920 -> bounce/clips/<name>/out.mp4
```

## Local arrangement

- Python 3.12 venv at `.venv/` with `requirements.txt` installed
  (numpy, scipy, pillow, opencv-headless, soundfile, pocketsphinx, edge-tts).
- FFmpeg: system `/usr/bin/ffmpeg`.
- Blender: local portable install under `tools/` (path set in `settings.json`).
  The engine code targets Blender 5.x (`BLENDER_EEVEE`); 4.5 LTS fails that enum,
  so Blender 5.3.1 is used. A fallback to `BLENDER_EEVEE_NEXT` was patched in
  `bounce/render/blender_render.py` so 4.2–4.5 also works.
- `settings.json`: voice = free edge-tts (`en-US-AndrewNeural`, speed 1.1),
  `render_jobs: 1` (this VM's RAM is tight — do not raise to 3–4).
- `make_video.py` patched: demo/preview now honour `render_jobs`/`--jobs`
  instead of a hard-coded 4 parallel Blender jobs.
- `audio_tools/make_voice.py` patched: a failed voice attempt no longer leaves
  an empty `vo_raw.mp3` behind (which blocked the next run).
- Skills installed for Luna: `make-town-video`, `town-story-scripts`,
  `new-character`, `town-story-setup` in `~/workspace/custom-skills/`
  (originals remain in `.claude/skills/`).
- No keys: `keys.env` is the empty template. ElevenLabs / Roblox API keys are
  optional and were not added. Never paste keys into chat.
- System libs for headless Eevee (installed via apt, may need reinstalling after a VM
  replacement): `libegl1 libegl-mesa0 libgl1-mesa-dri libxkbcommon0 libxi6 libxxf86vm1
  libxfixes3 libxrender1 libsm6`. Without `libEGL.so.1` Blender fails with
  "Couldn't open libEGL.so.1" and every segment reports FAILED.
