# Town Story Engine

## Render Intelligence · V46–V55

New episodes automatically use [Render Intelligence V55](bounce/RENDER55.md). Run setup once after updating. The first optimization measures real EEVEE throughput on the machine that runs Blender. It can take several minutes, especially with software graphics.

```sh
python setup_check.py --fix
python make_video.py hardware
python make_video.py optimize
```

Use `estimate <name>` after alignment, `monitor <name>` during a render and `resume <name>` after an interruption. The queue limits concurrent jobs using measured throughput, scene complexity and live memory pressure. The final stays at 1080×1920 with at least six samples. Check `v55` for every beat and inspect the decoded video after export. Run `python tools/check_render55.py` for offline tests.

## Story writing and audience retention · V36–V45

Every new production runs [Story V36–V45](bounce/STORY45.md), including episodes written by hand. Generate a draft from 30 ranked ideas or bring your own English script. Open `bounce/clips/my_episode/story_report.html` for opening alternatives, plot, repetition and timing checks. Stage the action and inspect the aligned preview before export.

```sh
python make_video.py new my_episode --generate
python make_video.py story my_episode
python make_video.py experiment
```

The default target is 65 seconds within a 55–75 second range. Select one of eight genres or a duration trial with `--slot 1` through `--slot 12`. Import completed stories and comparable YouTube CSV data locally **before** starting new drafts. The guide explains how to map older episodes, review retention drops and run the offline tests. Editorial scores cannot predict virality.

## World Expansion · V26–V35

New productions automatically use V35 with all ten World Expansion stages, Cinematic V16–V25 and V11 acting. The engine now has 80 locations and 605 prop entries, including 266 handheld items and 82 wearables. Entries include variations within shared 3D design families. New beats use `set` = `auto`. Explicit staging takes priority.

Read the [World guide and import instructions](bounce/WORLD.md) before the first preview to include past episodes in local repetition checks. Inspect `world_report.json` and the `v35` section of visual review. Run `python tools/check_world35.py` for regression tests.

## Cinematic production · V16–V25

Every production uses all ten cinematic modules on the V11 acting base. Run `python make_video.py new episode_name --script script.txt`. No flag is required. For an existing draft, remove old version pins, disabled modules and `manual_direction`, then run a fresh preview and inspection. Original archive folders retain their historical settings. See the [configuration and production guide](bounce/CINEMATIC.md) and run `python tools/check_cinematic_v25.py`.

V9 checks distinguish the quoted school command “Walking feet!” from walking and a raised hand from hand contact.

Make **"In this town..."** story videos: the vertical Roblox-style Shorts where a weird rule runs a whole town.
Blocky characters in real Roblox clothing, bouncy animation, a narrator, one-word captions, fast cuts. You
describe the idea; **Claude writes it, stages it, voices it and renders it** on your own computer.

[Official cast and retired characters](README-FINAL.md) — only the ten official characters may appear in new videos.

**Cost:** everything is free except Claude. You need a **Claude Pro plan** (or higher) to use Claude Code. Voices,
music, Blender and all the tools are free.

---

## Start here (about 15 minutes, no coding)

New to all of this? **[TUTORIAL.md](TUTORIAL.md)** walks through every click, with what you'll see at each step.

### 1. Get Claude

1. Get a Claude plan at **https://claude.ai** (Pro or higher includes Claude Code).
2. Install the **Claude desktop app**: **https://claude.ai/download**, and sign in.

### 2. Get this folder

1. On this GitHub page, click the green **Code** button, then **Download ZIP**.
2. Open your Downloads, right-click the ZIP, click **Extract All**, and put it somewhere easy, like your Desktop.

### 3. Open it in Claude

1. In the Claude app, click **Code** (top left).
2. Choose this folder (the one with `README.md` in it) as your project folder.
3. Type: **`set me up`** and press Enter.

Claude checks your computer and installs what's missing: Python packages, FFmpeg (glues picture and sound
together) and **Blender** (the free 3D program that draws the video). It explains each step and tells you if you
need to click anything. Then it makes a short **test video** so you know it all works.

### 4. Make videos

Just talk to Claude:

- *"Make a video: in this town, every time you lie, your nose grows."*
- *"Give me 3 video ideas."*
- *"Here's my script: ..."* (it uses your words exactly)
- *"Show Noir discovering that Polly packed an extra lunch for him."*

Your finished video appears at `bounce/clips/<name>/out.mp4` (1080x1920, ready for Shorts / TikTok / Reels).
Every finished video also has an upload package in `upload-packages/` with its title, description, and tags. Starting a
clip creates a draft; Claude completes the upload copy before handing the video over.

---

## Current production defaults

All agents must follow [the production rules](AGENTS.md) and
[the inspection procedure](README-FINAL.md#pengawasan-produksi). New productions
require independent narration alignment, a complete preview and written frame
inspection before final export. Run `python tools/check_production.py` for offline
policy tests. Set `TOWN_PUBLIC_CHECK=1` for setup checks without personal configuration.

New expressive plans automatically use [acting version 11](bounce/STORY_PIPELINE.md#acting-version-11)
and the `crush_jumps` direction style. This applies to hand-written plans with no version.
V10 varies ordinary automatic shots over a six-cut history, protects dialogue and action,
frames named static props in free cuts and tries up to eight camera placements when a face
is blocked. Check `v10` for repairs and remaining warnings. Both preview and MP4 review
use projected eye patches; these are estimates, not proof that a face is clear.

V11 adds character-specific listener reaction delays and a restrained head/torso micro-response over V9 gaze tracking. V10 camera repair remains active; authored actions and fixed/contact actors are excluded. V11 is required for production. Run `python tools/check_acting_v11.py`.

V12 adds a final-video QC warning for sustained near-white clipping in visible head regions. V13 reports integrated loudness and true peak measured from the delivered MP4 in `final_qc.json`; out-of-target values need review and are not automatically fixed. V14 warns when measured frame-to-frame motion across the first three seconds is very low. It cannot judge whether the story hook makes sense; review the opening manually. Run `python tools/check_cinematic_v14.py` to test opening motion and final-overlay obscuration thresholds.

V15 stamps expressive renders per segment. An edit to a beat invalidates that segment and later beats that inherit continuity, without invalidating earlier segments. `--force` still renders all requested segments. Check with `python tools/check_segment_cache_v15.py`.

The expressive gesture library includes `reach`; the prop library includes hand-held `bell` and `napkin` assets. Check with `python tools/check_last_bell_assets.py`.

The production audit applies inherited V8/V9 action checks to V11 plans. Waivers must match active PRODUCTION codes exactly, include a reason of at least 15 characters, and cannot suppress measured V9 results. Check with `python tools/check_production_v11.py` and `python tools/check_waivers.py`.

V9 retains V8 body-aware pointing, expression protection and measured English delivery. It adds
narration-to-action matching, action and target visibility, contact solving, single-object handoffs,
independent articulated shadows in world space, completed travel checks, context-matched gesture
choice, blended motion and weight shifts, anticipation and follow-through, character activity balance,
pose continuity, stronger hair and eye visibility, emotional progression, expression and gaze variety,
listener reactions, restrained romantic eye contact, cause-action-response coverage, adaptive camera
rhythm and opening and ending composition. Final QC decodes the MP4 after captions and audio, then
checks size, frame count, sound, obstruction, hair and eye risk, frozen frames and action overlays.
Review semantic and visual findings under `v9` in `visual_review.json` and inspect the finished MP4.
V7 continues motion, pacing, contrast and frame comparisons with `crush_jumps` under `regression_v7`.
The inherited V6 layer keeps Polly’s smile during speech, tracks eye contact across different heights, and times
flight and landings to the story. The director varies full-body reactions and gestures,
frames dialogue and reactions, and adds quiet sound effects around speech.

Run `python make_video.py check <clip>` before preview. Review the `V10 REVIEW` messages
and inspect `visual_review.json` after rendering. Active speaker visibility is a projection
estimate. Check the eyes, mouth, contact and comic timing in the preview.

Run `python tools/check_acting_v10.py`, `python tools/check_acting_v9.py`, `python tools/check_acting_v8.py`, `python tools/check_acting_v7.py` and `python tools/check_acting_v6.py` for the offline integration test. The V5 movement
controls (`approach`, `retreat`, `teleport`) remain available. Run `python tools/check_acting_v5.py`
to test V5 separately. Explicit versions, archived productions and previous episodes retain
their settings.

V4 adds emotion history, gesture recovery, paired reactions and timed camera coverage
to the Lie Once direction style. It estimates speaker visibility and reports dominant
face textures. Preview and final renders write `visual_review.json` inside the clip folder.
Run `python tools/check_acting_v4.py` for the offline regression test.

V4 through V10 retain the [V3 controls](bounce/STORY_PIPELINE.md#acting-version-3).
Story cues protect key expressions. All ten cast members have gesture preferences,
reaction timing and distinct movement rhythms. Camera framing follows dialogue and action.
Captions avoid faces, hands and props when possible. Run `make_video.py check` before
preview to inspect baked expressions. Run `python tools/check_acting_v3.py` for V3 compatibility checks.

Version 2 varies camera angles, uses speaker cues for lip sync, adds brief facial reactions
and tracks recent gestures. Eyes lead head turns, listeners respond at different times,
and landings adapt to jump height. Characters follow offered items with their gaze.
Subtle gaze changes retain fractional timing and direction until eye textures are
placed at whole-pixel coordinates.
Caption placement and pre-render checks complete the ten changes. Dialogue attribution
can be ambiguous. Mark the speaker explicitly and review the preview before export.

- **Permanent protagonist and narrator** — Noir plays `hero` and narrates every new episode.
  All other official characters are supporting roles. Bundled legacy characters are retired.
  Stage Noir in the opening, ending and every beat marked `key_beat: true`. Give Noir at least
  as much scene time as each supporting character.

- **Official cast** includes Noir, Polly, Rex, Finn, Zoe (lavender bob), Miss Hart, Principal Cole
  (grey mustache), Mom, Grandma Rose and Mayor Grant. All ten have expressive profiles.
  The roster applies to extras and followers too. See the [cast guide](README-FINAL.md)
  and [agent rules](AGENT.md). Archived episodes keep their existing cast.

- **Direction** follows *Lie Once, Your Crush Jumps*. New plans use short action beats, timed facial
  reactions and a mix of medium, close and extreme close shots. Aim for a visible action or
  reaction every 1–2 seconds. Review the staged preview for meaning
  and timing. The final export checks gesture density, reactions, action gaps and camera variety.

- **Animation:** new clips automatically use the expressive style, with polished gestures, idle movement, blinks,
  dynamic gaze, expression continuity, lip sync, phoneme cues, and subtle hair motion and fit.
- **Story length:** new episodes target 1:30-2:30, with a default narration target of 2:25. The story should earn its
  length through escalation and resolution; shorter premises stay short.
- **Voice:** free Microsoft Edge TTS with the English `en-US-AndrewNeural` voice. Kokoro is also available as a free,
  offline voice.
- **Final render:** vertical 1080x1920, at least 6 samples and measured V55 parallelism.
- **Upload copy:** `make_video.py new` creates a draft at `upload-packages/<slug>-upload-package.md`. Complete the
  title, description, and comma-separated tags before delivery.

## Publishing engine upgrades

After each engine upgrade, the project agent follows [AGENTS.md](AGENTS.md), verifies the
change and updates this README and the relevant guides. The agent runs
[finish_upgrade.py](tools/finish_upgrade.py) with reviewed paths to commit and push to
private `azhar0407/town-story-engine-pc` on `main`. The script checks the GitHub commit
and README file hashes after publication. It requires Git, authenticated GitHub CLI and
the project Python environment. Saving a file or rendering an episode does not trigger a push.
Credentials, machine settings, episode outputs and caches stay local.

## Free options

| part | default | other free option |
|---|---|---|
| the brain (script, staging) | (needs Claude Pro) | Claude API key also works in Claude Code |
| voice | **Microsoft Edge TTS**: free, no account; English default is `en-US-AndrewNeural` | **Kokoro**: free, offline, runs on your PC |
| music | a soft background bed is made for you | drop any instrumental in `audio/music.mp3` (free: YouTube Audio Library, pixabay.com/music) |
| drawing the video | **Blender** (free) | |
| characters | [10 official characters](README-FINAL.md) | retired assets for archived episodes only |

Change the voice in `settings.json` (Claude can do it for you: *"use a girl's voice"*, *"switch to Kokoro"*).
Roblox API keys go in `keys.env`, which never leaves your computer.

**This project never asks for your Roblox password or browser cookie.** If any tool asks for your `.ROBLOSECURITY`
cookie, don't give it: that's how accounts get stolen.

## What your computer needs

- Windows 10/11 or a Mac (Linux works too). Tested on Windows 11.
- About 3 GB free space (Blender + this folder + renders).
- Any normal computer works; a graphics card makes rendering faster. A 60-second video takes roughly 5-30 minutes
  to render in full quality, depending on the computer.
- Internet for the free voice (or use the offline Kokoro voice).

## For the curious: doing it by hand

Claude runs these for you, but you can too:

```
python setup_check.py --fix                         install / check everything
python make_video.py cast                           list the ten official characters
python make_video.py new my_video --text "In this town, ..."
# stage bounce/clips/my_video/plan.json with cast.hero and narrator set to noir
python make_video.py voice my_video                 narration + word timings (adaptive target)
python make_video.py check my_video                 fix every problem it lists
python make_video.py preview my_video               quick look
python make_video.py final my_video                 full quality
```

How it works: `plan.json` says, for each sentence, where it happens, who stands where and what they do on which
word. The engine animates it with spring physics, picks camera shots, adds extras, footsteps and effects, and
Blender renders it. Details: [bounce/STORY_PIPELINE.md](bounce/STORY_PIPELINE.md).

## Problems?

Tell Claude what happened (*"it says Blender was not found"*). The `setup` skill knows the usual fixes. Or run
`python setup_check.py` and read the `[MISSING]` lines.

## License

The code and docs are MIT licensed (see [LICENSE](LICENSE)): use them, change them, make money with your videos.
Included third-party assets keep their own terms: Roblox avatar items and models belong to Roblox and their
creators (bundled so the tool works out of the box; use them under Roblox's terms); sound effects are from Kenney
(CC0) and BigSoundBank (free, don't resell the raw sounds), see `assets/sfx/LICENSES.md`; ground textures are
ambientCG (CC0); fonts Fredoka and Montserrat are SIL Open Font License. Not affiliated with Roblox.
