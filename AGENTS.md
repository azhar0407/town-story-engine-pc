# Town Story Engine

Every AI agent must read the production rules below, AGENT.md and README-FINAL.md
before work. Before ideas, writing, voice, animation, camera, expressions or QC,
verify the origin and visibility, run `git fetch origin main` and compare `git rev-parse HEAD`
with `git rev-parse origin/main`. Use the latest reconciled engine and report its
commit and acting version. Never silently downgrade or overwrite local work.

## Mandatory production rules

Every production requires the latest expressive pipeline (V11 acting, crush_jumps,
all Cinematic V16–V25 modules and [World V26–V35](bounce/WORLD.md) and [Story V36–V45](bounce/STORY45.md)). Leave the version and cinematic settings at
their defaults. Do not disable individual modules or use manual_direction.
Review story_report.html with current word timings, check the first three seconds,
story repetition, emotional turns, clues, gaps and ending. Resolve script and plan
differences before voice. Respect authored scripts and the episode's frozen history.
Review world_report.json, V35 staging, V25 findings and studio.html alongside the inherited checks. Keep continuity,
expression continuity, 3D gaze, background actors, automatic camera (omit shots or
use an empty list), automatic foley, visual review and frame validation enabled.
Protect important expressions with story_cues. Record any exception with a precise
reason in the episode plan and show it to the user. Never silently dismiss a warning.

Noir is the hero and narrator. Use only the ten official cast members in AGENT.md for story roles.
Require [V111–V160](bounce/CITY160.md) on new productions. Use registered residents for background actors and followers.
All clothing must come from verified Roblox catalog looks. Inspect city160.json against the preview,
including outfit continuity, duplicate heads, clipping, shadows and crowd visibility.
Mark the opening, ending and every turning point with key_beat true and show Noir.
Start the first sentence with “In this town”. Apply [V161–V190](bounce/RETENTION190.md).
Require [V191–V220](bounce/VISUAL220.md) with visual_version 220 on new productions. Inspect visual220.json for actual effects, color and warnings per beat. Review final_qc.json v220, especially flicker, face visibility and clipping. Keep V218 device limits.
Use retention_version 190. Review retention190.json after alignment and final_qc.json v190.
For the short trial show the effect immediately, state the rule within two seconds,
resolve before 30 seconds and check the loop muted and with sound. Use two titles,
each at most 40 characters, with stakes first and one emoji. The title suffix is optional.
Keep private analytics outside Git. Import 24-hour and seven-day observations separately.
Use free English edge-tts en-US-AndrewNeural only. No ElevenLabs, paid voices or
Indonesian dub. Auto-generated stories start at 40 seconds (35–45 seconds and 90–110 words) unless comparable data, explicit targets, genre or slots apply. Use --profile standard for the original duration logic. Align real narration audio to
words before staging captions, gestures, peaks, flight or sound. Never estimate timings.
Require [Render Intelligence V46–V80](bounce/UNIVERSAL80.md) for every new production.
Use AUTO by default. Let the short Blender probe choose local shading, samples and jobs.
Require [Studio V81–V110](bounce/STUDIO110.md). Use produce to select delivery on creation.
Preserve the episode clock through preview, final and resume. Check delivery110.json
when generated. Review direction110.json, repairs110.json, review110.json and review110-*.jpg.
Standard output keeps 540x960 preview and 1080x1920 final at 24 fps. Software rendering
uses QUICK with one sample, preview shading and up to two jobs. Reserve full
adaptive calibration and high-sample references for explicit requests.
Run check, preview, inspection, final and audit. The produce command can resume
these stages. Review production80.json, storage, v55 evidence on every beat,
monitor55.json and final_qc.json. Report all warnings.

Match actions, counts, props, sets and expressions literally. Never stage token actions
to satisfy a check. Negated actions must not be performed. Use native teleport with
three variants across repeated occurrences. Use fly/land with word peak_at when narrated.
Target peak error ≤0.15 s, important holds 0.7–1.5 s, mean shots 0.9–1.2 s and
32–40% arm activity per lead. Inspect consecutive and romantic framing for repetition.
For V8, ensure pointing matches the narrated hand, target and count. For V9 and V10, check action ownership, word timing, travel completion, physical contacts, props and world-space shadows on the rendered timeline. Review projected visibility and never waive a failed action as a token action.

Run check and preview. A failing check blocks preview, final and post. Require a current
check55.json and current V220 render stamps with V80 device evidence. Require the Andrew receipt in audio/voice55.json and matching preview55.json before final or post. Run python make_video.py audit <clip> after export and review production_audit.json. Review motion55, action peaks
and the decoded MP4. Never waive missing narration evidence or approve silent audio.
See [V55.2 validation](bounce/VALIDATION55.md). Visual QC is token-budgeted (see below): rely on the
programmatic checks first (`make_video.py check`, `visual_review.json` warnings,
`final_qc.json`), then inspect beats through downscaled contact sheets that group
several beats per image, not one full-size frame or sheet per beat. Open individual
frames only for key beats, manual shots, and beats flagged by a warning or an
ambiguous sheet tile. Still record one concrete inspection note per beat following
[the inspection procedure](README-FINAL.md#pengawasan-produksi), checking foreground
obstruction, slabs, head crops, duplicate faces, expression loss, Polly’s smile,
props and literal correspondence. Review V10 camera repairs, remaining obstructions and eye warnings. Report V10 REVIEW (V9/V8/V7/V6 REVIEW for older episodes),
exceptions and unresolved findings every time. Neither zero problems nor an empty
review certifies upload quality. Inspect the final output through a small contact
sheet plus any flagged timestamps, not frame by frame. Review and finish the
automatic upload package including both titles, hook-matched description, tags,
pinned comment and platform settings before delivery.

## Token budget (mandatory)

Context is re-sent every turn, so cost per turn equals current context size.
Keep sessions lean:

- One session per episode milestone. Start a fresh empty session (never a branch
  or fork, which copies the whole history) for the next episode or milestone,
  carrying only a short written handoff. Compact at ~100k context tokens;
  above ~150k, stop and hand off to a fresh session.
- Never recursively list, search or measure `bounce/` (render cache, hundreds of
  GB, >100k files). Address the exact clip folder and known filenames only.
- Cap command output: pipe through `Select-Object -First`, `Measure-Object`,
  or extract only the needed fields from JSON (`plan.json`, `visual_review.json`,
  `final_qc.json`) with a script instead of printing whole files or logs.
  Summarize logs by counts and last error lines, never dump them.
- Visual input budget: downscale contact sheets (max ~720px wide, JPEG) and
  group at least 6 beats per sheet where legible. Do not view the same frame
  twice; after a fix, re-inspect only the changed beats.
- Batch independent tool calls and instructions instead of many small turns.
  Prefer programmatic verification (checks, metrics, ffprobe, pixel tests)
  over looking at images whenever it can decide the question.

Follow [AGENT.md](AGENT.md) and [README-FINAL.md](README-FINAL.md) for production.

## Finish every engine upgrade

Unless the user explicitly asks otherwise, complete these steps automatically after an upgrade.
For each engine upgrade, synchronize the README version badges, CLI reference, production
examples, prerequisites, output paths, QC rules and version history with the implementation.
Verify relative links and compare the examples with `python make_video.py --help` before
publication.
For each release, update the production defaults, mandatory checks and regression tests
together so the latest modules run without extra flags.
Review the changes, verify the affected behavior, update README.md and relevant guides, and
run `.venv\Scripts\python.exe tools/finish_upgrade.py -m "Describe the upgrade" README.md <other paths>`
from the repository root. Supply only individual reviewed engine and documentation files.
Exclude unrelated work, episode content, credentials, local settings, videos and render caches.
Check the diff for sensitive content before invoking the script.

The only approved destination is azhar0407/town-story-engine-pc on main.
The owner confirmed public visibility. Use the explicit `--public` flag while
GitHub reports public. The helper verifies the repository, visibility and branch.
Review public diffs for sensitive information before staging. Install espeakng-loader for offline tests. The publication helper runs tools/release_tests.py automatically before staging.
Never force push. If publication fails, inspect the local and remote commits, repair the
cause and verify the remote commit and README before claiming success. Report the commit
ID, verification results and any remaining local changes. A video production task alone
does not trigger publication.
