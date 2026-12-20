# Town Story Engine

Every AI agent must read the production rules below, AGENT.md and README-FINAL.md
before work. Before ideas, writing, voice, animation, camera, expressions or QC,
verify the private origin, run `git fetch origin main` and compare `git rev-parse HEAD`
with `git rev-parse origin/main`. Use the latest reconciled engine and report its
commit and acting version. Never silently downgrade or overwrite local work.

## Mandatory production rules

Use the current expressive defaults (currently V9, crush_jumps). Keep continuity,
expression continuity, 3D gaze, background actors, automatic camera (omit shots or
use an empty list), automatic foley, visual review and frame validation enabled.
Protect important expressions with story_cues. Record any exception with a precise
reason in the episode plan and show it to the user. Never silently dismiss a warning.

Noir is the hero and narrator. Use only the ten official cast members in AGENT.md.
Mark the opening, ending and every turning point with key_beat true and show Noir.
Start the first sentence with “In this town” and end the title with “in This Town”.
Use free English edge-tts en-US-AndrewNeural only. No ElevenLabs, paid voices or
Indonesian dub. Target 90–150 seconds, default 145. Align real narration audio to
words before staging captions, gestures, peaks, flight or sound. Never estimate timings.
Final delivery stays at 1080x1920, 6 samples and 2 jobs.

Match actions, counts, props, sets and expressions literally. Never stage token actions
to satisfy a check. Negated actions must not be performed. Use native teleport with
three variants across repeated occurrences. Use fly/land with word peak_at when narrated.
Target peak error ≤0.15 s, important holds 0.7–1.5 s, mean shots 0.9–1.2 s and
32–40% arm activity per lead. Inspect consecutive and romantic framing for repetition.
For V8, ensure pointing matches the narrated hand, target and count. For V9, check action ownership, word timing, travel completion, physical contacts, props and world-space shadows on the rendered timeline. Review projected visibility and never waive a failed action as a token action.

Run check and preview. Inspect frames from **every** beat including manual shots before
final. Check foreground obstruction, slabs, head crops, duplicate faces, expression
loss, Polly’s smile, props and literal correspondence. Record each finding following
[the inspection procedure](README-FINAL.md#pengawasan-produksi). Report V9 REVIEW (V8/V7/V6 REVIEW for older episodes),
exceptions and unresolved findings every time. Neither zero problems nor an empty
review certifies upload quality. Inspect the final output too. Review and finish the
automatic upload package including both titles, hook-matched description, tags,
pinned comment and platform settings before delivery.

Follow [AGENT.md](AGENT.md) and [README-FINAL.md](README-FINAL.md) for production.

## Finish every engine upgrade

Unless the user explicitly asks otherwise, complete these steps automatically after an upgrade.
Review the changes, verify the affected behavior, update README.md and relevant guides, and
run `.venv\Scripts\python.exe tools/finish_upgrade.py -m "Describe the upgrade" README.md <other paths>`
from the repository root. Supply only individual reviewed engine and documentation files.
Exclude unrelated work, episode content, credentials, local settings, videos and render caches.
Check the diff for sensitive content before invoking the script.

The only approved destination is private azhar0407/town-story-engine-pc on main.
Never force push. If publication fails, inspect the local and remote commits, repair the
cause and verify the remote commit and README before claiming success. Report the commit
ID, verification results and any remaining local changes. A video production task alone
does not trigger publication.
