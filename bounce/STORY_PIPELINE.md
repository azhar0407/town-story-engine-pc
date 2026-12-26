# Story pipeline: script to finished "In this world" Short (bounce engine)

This is the template every new video follows. The smallest complete example is `examples/demo/` (script.txt +
plan.json); `python make_video.py demo` renders it. The steps are:

1. Script.
2. Voice + timings.
3. `story.py` (segments).
4. Preview.
5. Fix.
6. Final.
7. Post.
8. Complete upload title, description, and tags in `upload-packages/<slug>-upload-package.md`.

## 0. What every video needs (fixed decisions)

| area | rule |
|---|---|
| animation | Potemer-style spring animation (STYLE.md, ENGINE.md, BOUNCE_ANIMATION_GUIDE.md). Never compromise it. |
| cuts | A cut or camera change at least every 3 s. Hard cuts. A whoosh only when the place changes. |
| scenes | **Every line happens in the place the script names.** School → hallway with lockers and kids. Walking to school → sidewalk with the school behind and a bus passing. Cafeteria → counter, trays, lunch lady. "In the mirror" → bedroom with a real mirror. |
| fullness | Backgrounds are never empty. Extras walk the lanes and stand in groups (moves/crowd.py), set dressing fills every angle. Skip extras only where it makes no sense (alone in a bedroom, at night). |
| captions | ONE word at a time, lowercase. Fredoka Bold, white, thick black outline, soft shadow, pop-in. Cap height 34/540 of the width, baseline 61 % down. No speech bubbles. |
| colour | Vivid but not crunchy: `tools/grade.py` preset `vivid` (v2: slightly brighter, less contrast/saturation than v1). Applied to every frame in post. |
| music | Instrumental only: no sung words. Check a downloaded track with faster-whisper and cut around any vocals. Bed 21 dB under the voice, ducked under speech. |
| sound | Foley on everything visible: footsteps per surface, body falls, cloth, landings. Story accents (sparkle, ding, boing) on the beats. Quality samples only (assets/sfx). **No ambience beds** (street/hallway/park noise reads as hiss): `story_render.py` leaves them out unless `--ambience` is passed. |
| voice | `python make_video.py voice <name>` makes it from script.txt with the voice in settings.json (free Microsoft voice by default; Kokoro offline; ElevenLabs with a key). A recording at `audio/vo_raw.mp3` always wins. |
| story length | [Story V36–V45](STORY45.md) targets 55–75 seconds by default (65 s), or the selected genre or experiment range. |
| upload metadata | Every finished video has a completed upload package with a title, description, and comma-separated tags in `upload-packages/<slug>-upload-package.md`. `make_video.py new` creates a draft; fill it after the story is set and before handoff, in the narration language (English by default). Include these fields and the package link when delivering the video. |

## 0b. The hook: motion from frame 1 (rule 2026-11-18)

The first 1-2 s must show the rule happening AND be full of motion: the first frames are what stops the swipe.
- The line's action is visible in the first frames, not after a setup (no standing, no slow push-in on a still person).
- Something big and fast happens immediately, and it is **this story's own action** (rule 2026-11-19):
  - Design the hook from the premise. Ask: what is the most eye-catching moment of THIS rule firing? Show that.
    "Every photo makes you fall 10 feet" -> a flash goes off and the kid drops out of frame mid-pose.
    "Followers follow you" -> a flood of kids pours around a corner behind one boy.
  - It does NOT have to be someone running at or past the camera. That is one option among many and must not
    become the default. Don't repeat the previous video's hook action.
  - Other kinds of action: a fall or launch, a transformation at its peak, a crowd surging, an object crashing in,
    a reaction chain (one thing knocks over the next), a sudden reveal, a slam, a collision, a counter exploding.
    Start mid-action at its peak.
  - The test: with the sound off, does the first second make someone stop scrolling, AND hint at the rule?
- Use the strongest camera energy here: a low wide with the action crossing frame, a `kick`/`punch` on the impact,
  a whip or fast follow. One cut inside the first 1.5 s is fine; three static shots are not.
- Sound lands with it from frame 1 (whoosh, impact, sparkle on the rule), on top of the first spoken words.
- Check: export frames 1-12 of the hook segment as a strip. If any of the first 6 frames looks like a still photo,
  restage the hook.

## 0c. Viral hooks: how to design the first 2 seconds

The hook is the most important part of the video. It must stop the swipe in the first frames.

1. **Show the rule's payoff, not its setup.** Start at the most visual moment of the premise, the one that makes
   a viewer think "wait, what?". For example, if the rule were "you earn a coin per step": a kid sprints with
   coins spraying out behind him. (Example only; don't reuse.) **Every video gets its own hook action, invented
   from its premise. Never default to "character runs into or past the camera"; vary it from video to video.**
2. **Motion fills the frame within 6 frames.** Whatever action fits this premise: a fall, a launch, a crowd
   surge, a transformation in progress, a crash, a chain reaction, a reveal. Plus a camera hit on the peak (kick
   or punch).
3. **Close and tight.** Medium or close framing, a low or wide angle with depth, the subject big in frame. No
   establishing wides.
4. **Sound on frame 1.** A whoosh, impact or sparkle under the first spoken words.
5. **It connects instantly.** The action IS the rule from the first sentence, so the narration and the picture
   say the same thing within 1 s.
6. **Fast.** At least two cuts or one continuous fast move in the first 2.5 s. Nothing holds still.

In plan.json, the first beat starts its main action at "w0", in frame and close to the camera. `make_video.py check`
passes the hook if, in the first second, a person moves 2.5+ studs from where they started (run, fall, launch,
crowd surge), a moving prop with a `path` travels 2.5+ studs (crash, thrown object, vehicle), or a body changes
size (girth 0.3+). Otherwise it fails the hook and prints what it measured.

## 0d. Making and keeping new sets

When no set in `core/setinfo.py` or `render/setlib/*.json` fits the line's place, build one:

1. Create `render/setlib/<name>.py` with `build(rng, lk)`. Use the helpers from `sets.py` and `sets_school.py`:
   - `Batch` boxes;
   - `grass_mat` / `concrete_mat` / `asphalt_mat` and `checker_mat`;
   - `text`, `place(model_id, ..., occ=True)` for free-standing props;
   - `cutaway(...)` for indoor walls;
   - `school_bus`.
   Model `render/setlib/north_pole.py` on these. Actors stand around the origin and the camera comes from +y: keep
   that side clear.
2. Write `render/setlib/<name>.json` with use, look, surface, stage, lanes and spots (copy `north_pole.json`).
3. Check every catalogue model with `tools/model_preview.py` before using it, since many are broken.
4. Run `SET=<name> python bounce/run.py bounce/scenes/settest.py --sheet-only --out <tmp>` and look at the 6
   stills: full background, no camera inside props, no empty sky or void.
5. Keep it. It is now in the catalogue for every future video.

Saved sets: `north_pole` (Santa's Workshop, snow, tree, sleigh, reindeer).

## 0e. Characters

`python make_video.py cast` lists the [ten official characters](../README-FINAL.md).
All other bundled characters are retired, including for extras and followers. Historical
examples below describe archived episodes only.

## 1. Script

For every production, follow [Story V36–V45](STORY45.md). Use `python make_video.py new <name> --generate`
or supply your own script with `--script`. The 2.85 words/second budget only helps size the initial draft.
Review the ranked ideas, the opening, escalation, reversal and payoff in `story_report.html`. Name the place
of every beat and stage the narrated actions. Keep the words in the plan and script synchronized.

## 2. Voice and timings

```
python make_video.py voice <name> [--target <seconds>]
```

This makes `audio/vo_raw.*` if absent, tightens pauses, applies the episode target with a 1.06× speed cap for
new episodes, and force-aligns every word into `timings.json`. Recheck actual duration, pacing and the first
three seconds. Use `--redo` after editing narration. Adjust the script if the recorded duration misses the goal.

## 3. Staging: `plan.json` (automatic) or a hand-written `story.py`

The normal path is `plan.json`: per beat, give the line, the set, the marks and the actions. `bounce/tools/plan_story.py` turns it into segments, with automatic shots, extras, a bus and sound. Its docstring is the format reference. Hand-write `story.py` only for something the verbs can't do.

### Default direction for new episodes

Noir is the permanent protagonist. Write the story from Noir's perspective and stage the main
decisions, consequences and emotional payoff on `hero`. Keep other characters in supporting
roles. A supporting character can have a solo cutaway. Noir must narrate every episode and
appear in the opening, ending and all beats marked `key_beat: true`. The engine prioritizes
the lead for reaction coverage. Final export checks that the lead appears in scenes totaling
at least as much time as any supporting role. This estimates presence from staged scenes.

Use *Lie Once, Your Crush Jumps* as the performance reference. Stage the premise at the first word,
then show the consequence and the listener's response. Write specific gestures and faces at the
spoken cues. Alternate medium action shots with close reactions and extreme close reveals.
Aim for a visible change every 1–2 seconds, about 60 performance beats for 90 seconds.
Keep a continuous stunt in one segment with multiple timed actions and cuts.

The default `direction` is `crush_jumps`. Word timing drives supplemental gestures and reaction
cuts in memory. Author prop inserts and special camera moves explicitly. Use beat-level
`"no_reaction": ["name"]` for frozen actors. Production rejects `manual_direction`
because it skips cinematic passes. Earlier version notes about disabling direction
or pinning older versions only apply to historical workflows. Review DIRECTION messages
in check and preview, then correct the staging before final export. Inspect the preview for emotion
and sight lines since automatic word cues cannot infer every story twist.

### Acting version 12

V12 leaves lighting and output untouched. Final MP4 QC warns when a visible head region has sustained near-white clipping across sampled frames. This is a review cue, not a reliable diagnosis or automatic repair; inspect flagged frames.

### Final audio QC V13

V13 reports integrated loudness and true peak measured from the delivered MP4 in `final_qc.json`; loudness outside -14 LUFS ±1 or true peak above -1 dBFS is a review cue, not automatic normalization. Silence is not treated as a loudness deviation.

### Retention QC V14

V14 measures average frame-to-frame pixel change in the first three seconds of the delivered MP4. Very low motion raises a review warning for a potentially static opening. This cannot determine whether the premise or action communicates the hook; inspect it manually. Run `python tools/check_cinematic_v14.py`.

### Incremental segment rendering V15

Each segment cache stamp includes a fingerprint of its timing, generated segment, relevant plan beats and render inputs. With continuity enabled, changes to an earlier beat invalidate that beat and later dependent segments; unrelated later beats do not invalidate earlier segments. Use `--force` to render all requested segments regardless of fingerprints. Run `python tools/check_segment_cache_v15.py`.

### Acting version 11

Production requires V11 with every cinematic module enabled. It inherits V10 camera behavior and V9 staging. During dialogue, free listeners receive character-specific delayed response windows based on their personality latency, followed by a small head/torso micro-response layered over V9 gaze. The speaker, fixed/contact actors and dialogue too short for a response are excluded. Authored actions remain unchanged. Run `python tools/check_acting_v11.py` plus the V10 and V9 regression checks.

### Acting version 10

V11 inherits this camera system from V10.
Omit shots or use `shots: []`. Use explicit actions for required choreography.
V10 keeps the V9 timeline, protected cues, dialogue windows, stunts, pointing and contacts.
On ordinary automatic singles, six recent cuts guide angle and distance. Emotional cues
adjust push or orbit. A free cut can show the listener just after a line, or a static
prop at the spoken name (unique `name` or `prop`, no path/show/hide). Verify inserts manually.

Before captions, the camera samples three moments per eligible shot and tries up to eight
placements on the same side, checking actors, arms, staged boxes and known furniture tops.
This does not trace arbitrary Blender geometry. Preview and final eye checks use projected
R6 eye patches; inspect flagged frames for fringe, glasses, blink or lighting artifacts.
`visual_review.json` keeps `v6`–`v9` and adds `v10` per beat. Each `cameras` entry lists
`at` (beat seconds), `on`, `attempts`, `changed`, selected `az`, `height`, `size` and
`remaining`. No warning is waived by a repair. Check `V10 REVIEW` and `final_qc.json`.
Run `python tools/check_acting_v10.py` for the offline regression checks.

### Acting version 9

Archived V9 plans use `acting_version: 9` with `direction: "crush_jumps"`.
Set version 8 explicitly to retain V8. V9 adds these 25 checks and acting controls on top
of the earlier versions.

1. **Narrated action matching** maps spoken verbs, named subjects, targets, props and negation to staged actions.
2. **Action visibility** samples the performer, target and contact or shadow across the action peak in the actual camera view.
3. **Subject-aware camera** frames the moving actor, active speaker, named target and required listeners together when the moment calls for it.
4. **Physical contact solving** uses both actors’ arm reach to stage a handoff, sleeve grab or cap pull.
5. **Single-prop transfer** animates one item between sender and receiver and keeps it in the receiver’s hand through the hold.
6. **Independent shadow motion** builds articulated shadow limbs with their own pointing, stretching, slumping, waving and grabbing.
7. **World-space shadow effects** follow the cast and set under camera movement and are rendered as part of the scene.
8. **Action completion** checks travel distance, contact, shadow movement and successful receipt at the word-aligned peak.
9. **Context-matched gestures** selects from the line’s emotion and avoids repeating recent gestures.
10. **Gesture transition blending** eases movement in and out around the action.
11. **Asymmetric body motion** varies the arms, head and torso instead of mirroring a rigid pose.
12. **Weight shifts** counter-rotate the legs and plant a support foot.
13. **Anticipation and follow-through** add a small preparation and recovery around generated gestures.
14. **Character activity balance** tracks how much each lead moves and favors quieter beats when activity runs high.
15. **Pose continuity** carries an unfixed pose into the next beat when the set and position still match.
16. **Hair and eye visibility** gives the newer Zoe and Rex hair room above the eyes and checks the final image for likely fringe obstruction.
17. **Emotional progression** adds a short, protected follow-up expression after important reactions.
18. **Expression diversity** avoids letting one face dominate a character’s readable shots.
19. **Eye contact and attention** aims the head and gaze at the current action, listener or romantic partner.
20. **Listener reactions** lets a listening character answer during the spoken line.
21. **Romantic interaction** gives Noir and Polly staggered glances, a brief shy look-away and a shared readable ending when the story supports it.
22. **Cause-action-response coverage** sequences setup, action and reaction shots around the event.
23. **Adaptive camera rhythm** adjusts cut spacing and changes repeated compositions.
24. **Opening and ending direction** prioritizes an understandable opening and a shared final frame when both characters belong in the ending.
25. **Final MP4 visual QC** decodes the finished file after captions and audio, then checks dimensions, frame count, audio duration, obstruction, freeze risk, eye coverage and overlays over important action areas.

Action timing uses the supplied word-aligned narration. If a beat leaves too little time
for a physical action, V9 reports the short window and omits the gesture instead of staging
a brief placeholder. Fix the beat boundary or action timing before preview. Review the
`v9` row in `visual_review.json` and `final_qc.json`. Final QC is an additional signal.
Inspect the exported video itself and resolve or explain every warning before delivery.
Run `python tools/check_acting_v9.py` for focused behavior checks.

### Acting version 8

Plans that explicitly set `acting_version: 8` retain V8 with `direction: "crush_jumps"`.
V8 includes the V7 stack below and adds 25 production controls:

1. Pointing solves toward a named actor.
2. Pointing can solve toward a world-space XY or XYZ target.
3. Authors may specify the left hand.
4. Authors may specify the right hand.
5. Authors may specify both hands.
6. When unspecified, the target's side determines the pointing hand.
7. The semantic check compares the narrated hand count/side with the staged action.
8. The semantic check compares a named narration target with the staged target.
9. Rigid arm inverse kinematics aims the arm toward the target.
10. Torso yaw turns toward the target while preserving a three-quarter face.
11. The support leg counter-rotates during that turn.
12. Foot planting corrects the pose shift so the supporting foot stays in place.
13. Three-dimensional gaze leads the head turn toward the target.
14. A resisted point adds a restrained oscillation.
15. A resisted point uses the other hand as a counter-action.
16. Generated filler arm gestures yield to an authored point.
17. Automatic coverage orbits to include actor, target and pointing hand.
18. Camera framing keeps the eye and target inside safe screen bounds.
19. Optional hand/eye inserts are timed from an authored point peak.
20. `V8 REVIEW` measures projected wrist and target visibility at the reveal.
21. The review checks pointing direction and hand separation across reveal frames.
22. Important expression cues stay protected through the V8 acting pass.
23. Optional `face_fx` adds a restrained blush tint.
24. Optional `face_fx` adds pallor or a sweat drop without replacing the face expression.
25. Recorded English narration gets phrase-level pace and pause shaping from its words,
    punctuation and measured quiet gaps; the final processed WAV is force-aligned again.

The audio mixer also ducks music and comic effects at measured gesture and punchline accents.
Render and performance fingerprints include the V8 direction, camera, review, delivery and
face FX code. Existing episode folders retain their explicit or mapped acting version. V8
applies only when the plan explicitly selects version 8.

Run `python tools/check_acting_v8.py` for isolated V8 behavior checks. Review the `v8` section
of `visual_review.json` alongside inherited V7/V6 findings and inspect rendered frames.
Semantic and projection checks are diagnostics; they do not replace visual review.

### Acting version 7

New expressive plans default to `acting_version: 7` when explicitly selected, with `direction: "crush_jumps"`.
Omit shots or use an empty list. Manual shots retain their timing and framing.
V7 extends the V6 controls below. Use word-aligned audio before directing actions.

1. Weight shifts and torso counter-rotation support the gesture arc.
2. Travel and gestures have preparation and recovery pulses.
3. The secondary arm relaxes independently from the leading hand.
4. Generated filler gestures use dialogue context and emotion.
5. Selection penalizes recently used gestures for the same avatar.
6. Lip curvature eases between expressions while story cues take priority.
7. Paired actors turn more directly toward the existing 3D eye target.
8. Opening teleports use departure and arrival coverage when available.
   A tracked opening action with no visible displacement of at least 0.65 studs
   in the first two seconds raises `b0.hook7`. Inspect untracked effects manually.
9. Rise and descent drive unequal leg swing and arm spread.
10. Landings add torso compression, head lag and recovery.
11. Protected reactions guide camera distance and push speed.
12. A four-shot history varies repeated singles.
13. Romantic listening adds a lean and tilt. A silent protected deadpan stare can
    receive a close-up with quieter arms.
14. Listener reactions use character-specific delays.
15. Automatic movement shots follow the subject and pull back for full-body action.
16. Idle sway uses the episode clock across cuts.
17. All ten official avatars have rhythm, amplitude and delay profiles.
18. Four consecutive projected arm overlaps or five saturated crown-to-eye matches
    flag possible obstructions. Inspect glasses, dark hair and hats manually too.
19. Punchlines add a delayed recoil without shifting dialogue or action peaks.
20. `regression_v7` compares against 35 shots from the local `crush_jumps` bake.
    Measure head/torso rotation above 0.96 rad/s between cuts, seconds per shot,
    median grayscale contrast and within-shot mean absolute pixel change at 6 Hz
    on 54 by 96 frames. Pixel metrics require rendered images. Values outside
    60–165% of the reference prompt review. These are diagnostics, not a quality score.

Run `python tools/check_acting_v7.py` for isolated tests. Read `v7` for per-beat
findings and `v6` for inherited checks. Review every beat and record any exceptions
as required by README-FINAL.md. Changing the V7 modules invalidates preview approval.

### Acting version 6

The existing `im_fine` episode retains V6 and `crush_jumps`. Direction runs on an in-memory copy. Explicit versions take
precedence. The original `blush_flight` and `say_name_behind` folders fall back to V5.
Use `manual_direction: true` on a beat to keep control of choreography and shots.
Leave `shots` empty for full automatic coverage. As before, simple repeated medium shots
can be replaced. Custom shots, prop inserts and existing contact and travel coverage stay intact.

**Facial performance, motion and timing**

1. Polly’s lip corners retain the expression during vowels, closed consonants and REST.
   Painted mouths return to the current emotional pose on REST.
2. Automatic gaze uses both posed head positions, including vertical separation.
   Explicit looks, contact work and `dynamic_gaze: false` bypass this tracking.
3. Flight accelerates into a rise or descent, then settles into a hover or landing.
   Choose `flight_style` from `slow`, `soft`, `normal` or `fast`. English words such as
   “slowly” and “suddenly” also guide duration.
4. Use `{"who":"hero","do":"fly","h":3,"peak_at":"w4"}` to arrive at three studs
   on the fifth word. A `land` peak marks touchdown. Without an explicit peak the engine
   looks for a matching word and keeps early opening action in place. Set `lock_time: true`
   with `at` and `dur` to keep manual timing. An explicit peak takes priority.
5. Expression validation compares protected cues to the original expression on the frame
   grid, including aliases such as `deadpan` that share a base texture.

**Gestures and interaction**

6. Recent gestures are tracked per avatar. Repeated incidental gestures can be exchanged
   for a compatible alternative. Set `lock_gesture: true` to preserve a chosen gesture.
7. Character-specific weight shifts coordinate shoulders, torso, head, arms and legs.
8. Preparation precedes accents and a smaller settling movement follows.
9. Comic flinches, gasps and double takes use opposing head and torso accents.
10. Emotional transitions fill free intervals around protected reactions. A smile can
    continue into the following line until the next facial cue.
11. Listeners turn to the active speaker and nod with character-specific delays.
12. The established romantic pair can glance away, reconnect and lean closer. Existing
    `romance` and `romantic_pair` controls still apply.

**Camera, sound and review**

13. Close shots account for the partner’s side. Tight reactions follow the face with
    reduced drift and an eye-level target.
14. Reaction cuts use gaps after dialogue and visible witnesses near flight or landing.
15. Two-shots require enough separation. Over-the-shoulder shots check individual body
    parts for obstruction and fall back to a single when the view is blocked.
16. Automatic effects use action timing, per-sound cooldowns and lower gain during speech.
    A plan or beat can set `auto_foley: false` to disable the added V6 effects.
17. Cuts adapt to dialogue boundaries, physical action, quieter exchanges and punchlines
    while preserving voice and caption timestamps.
18. `make_video.py check <clip>` reports active speaker samples, paired visibility,
    automatic coverage and scene effects. Preview and final rendering write the `v6`
    section of `visual_review.json` before assembly. It includes flight arrival times
    measured at 97% of observed travel, scene sound counts and errors. A missed height,
    timing error over 0.15 s, repetitive framing or poor speaker coverage calls for review.
    Incomplete frame counts, missing protected expressions, suppressed Polly smiles and
    invalid generated sound events stop V6 assembly. Projection and sampled pixel checks
    are estimates. Review the actual performance and audio in preview.

Run `python tools/check_acting_v6.py` for an offline test using temporary plans and
synthetic viseme timings. No voice generation or movie render is required.

### Acting version 5

Use `acting_version: 5` with `direction: "crush_jumps"` to reproduce V5. Use
`manual_direction: true` for a fully authored beat with existing action verbs. V5 travel verbs
need automatic direction. Keep complex choreography and prop inserts in custom shots.

1. A jump can align its apex with an English jump cue such as "feet left the ground".
   Set `peak_at` on a jump, gesture, reaction or teleport for an explicit word or beat time.
   Use `lock_time: true` with `at` alone for an authored start. Leave room for takeoff and landing.
2. Important emotions can hold for 1.05 seconds when the beat and next cue allow it.
   Aim for 0.7–1.5 seconds. Use `exact_hold: true` on a story cue with `min_hold` for a short insert.
3. Emotion and character determine automatic gesture strength. Authored intensity takes precedence.
4. Relaxed arm positions vary by character. Held objects, contacts and fixed poses take priority.
5. `approach` and `retreat` walk relative to `target`. Existing walks and runs can use `toward`
   or `away_from`. A two-person walk with a clear approach phrase can infer the other role.
   Use `lock_path: true` to preserve explicit `to` coordinates. Provide both starting marks.
   Leave the desired `distance` plus `clearance` (default 3.7 studs, minimum 3.1) for an approach.
6. Narrated reactions such as "Rex went quiet" can bring back a previously established actor
   on the same set if there is a clear mark. Otherwise check reports the missing role.
   Use `offscreen` with a list of role IDs for intentional exceptions.
7. Automatic camera cuts follow speakers, key emotions and action. Aim for a mean shot length
   of 0.9–1.2 seconds across an episode. Allow longer continuous stunts.
8. Emphasis shots push toward the subject and keep the camera near frontal for named reactions.
9. Physical comedy includes anticipation, a stronger impact pose and recovery. A timed jump
   can keep a startled expression through landing unless a story cue takes priority.
10. Gesture history, handedness and amplitude vary repeated actions. Teleports cycle through
    three landing poses with a short windup, flash, sound and settling movement.
11. Directed travel can show both actors before cutting in to the reaction. If the action
    overlaps speech, check the framing and author a dedicated shot when necessary.
12. Weight shifts, leg angles, torso rotation and head tilt follow arm accents at different times.
13. Romantic pairs coordinate glances and turn toward one another. Keep the V4 `romance` controls.
14. The last dialogue beat at the end of a plan gets punchline timing. Override `punchline`
    per beat. Leave a pause after the last word for the listener to react.
15. All ten official avatars have gesture preferences, resting angles, an accent hand and a
    movement scale. These follow the avatar even when a role uses an alias.
16. `make_video.py check <name>` inspects baked frames. Review peak errors over 0.15 seconds,
    short visible holds, missing reactions, repeated variants, travel direction and shared framing.
    These warnings are separate from blocking issues. The `v5` section of `visual_review.json`
    includes event measurements in beat-local seconds, distance changes in studs and arm counts
    across readable actor frames. A useful comparison for Noir and Polly is 32–40% of readable
    samples with either arm above 30 degrees. Review actual footage for clipping and acting quality.

Example actions for separate beats, with both roles placed in each beat

```json
[
  {"who":"hero","do":"jump","height":1.1,"peak_at":"w3"},
  {"who":"polly","do":"teleport","target":"hero","distance":3,"at":0.32},
  {"who":"polly","do":"approach","target":"hero","distance":1.2,"at":"w2"}
]
```

Run `python tools/check_acting_v5.py` for an offline check using temporary plans and
24 fps motion samples. It does not call Blender or generate narration.

### Acting version 4

Use `acting_version: 4` and `direction: "crush_jumps"` to reproduce V4 direction.
Explicit V2 and V3 plans retain their versions. Use `manual_direction: true` on beats
that need full manual control. Custom camera shots retain their framing.

1. The director tracks expression time per role and reduces reuse of dominant base textures.
2. Prior emotion, English story cues and pauses guide transitions back to neutral. V3 protected cues win.
3. Check estimates speaker visibility from head projection, facing and nearer heads. Review dialogue below 65%.
4. Free arms settle over 0.34 seconds after a gesture. Keep an intentional held gesture with `keep: true`.
5. Free actors limit body and head rotation during dialogue. Explicit looks, physical contact and travel retain priority.
6. Automatic edits alternate group framing, close reactions and tighter emphasis shots.
7. Target intervals vary from about 0.78 s for the hook to 1.42 s for romantic exchanges.
8. A listener cut can follow a line when there is enough time. Physical actions keep V3 coverage.
9. Shoulder, torso, leg and arm motion accompany dialogue and short glances follow landings or stops.
10. A small weight shift uses the story clock to carry motion across cuts.
11. Two-person conversations add delayed eye contact and partner-directed torso turns.
12. Noir and Polly have paired romantic acting when the text suggests it. Use `romance` (boolean)
    per plan or beat, and optionally `romantic_pair` with two official avatar IDs at plan level.
13. Mark a reveal with `climax: true`. Key beats with signs also trigger a response timed to the sign.
14. Short eyelid, gaze, brow and mouth changes depend on the available face layout and preserve speech.
15. Check prints advisory V4 findings separately from blocking staging issues. After segment rendering,
    `visual_review.json` reports projected expressions, base textures, repetitive shots and held poses.
    Pixel sampling checks for static images, low contrast and low detail around projected speaker faces
    before captions. These heuristics cannot guarantee unobstructed eyes or convincing acting.

Review any non-neutral base above 35% of at least 24 readable frames per character.
For example, `thinking` and `confused` share the `sus` base. Use `"allow_dominant": ["hero"]`
on an intentionally sustained beat to exclude that role's beat from distribution totals.
Keep the speaker in view for longer or adjust a manual cut if a line is hard to read.

### Acting version 3

These controls apply to V3 through V7 with `direction: "crush_jumps"`.
Keep manual choreography with `manual_direction: true`. Explicit V2 plans stay on V2.

1. Story cues take priority over important actions, scripted faces and inferred reactions.
2. Automatic reactions allow a short pause for inherited emotion across adjacent beats.
3. English narration and attributed apologies can trigger timed expressions. For ambiguous
   lines add a beat field such as `"story_cues": [{"who":"hero","face":"grin","at":"w3","min_hold":0.55}]`.
4. Check and render preflight inspect protected expressions in baked frames. Important cues
   require at least 0.18 seconds with the estimated face center in view. This does not test occlusion or pixels.
5. Recent gestures influence selection and closely spaced automatic gestures become facial reactions.
6. Automatic shots adjust framing and push speed for lines, reactions, flight and handoffs.
7. Flight adds drift, limb swing, head compensation, a school hall height limit and hair response to acceleration.
8. Receivers glance down, lean in and respond after a character-specific delay.
9. Shy and worried reactions briefly avert the eyes.
10. Speech drives nods and forward lean alongside V2 lip sync.
11. Caption placement balances head, hand and prop overlap and favors the previous baseline across cuts.
12. All ten official actors have individual gesture preferences, posture, response delay and rhythm.

### Acting version 2

The following dialogue controls also apply to V3. Keep dialogue
with its attribution in the same beat. Use `speaker` for a beat containing only direct speech.
For mixed narration and dialogue, mark the exact interval, with an exclusive end word.

```json
{
  "text": "She smiled. Nope.",
  "place": {"hero": [2.4, 0, 14], "polly": [-2.4, 0, -14]},
  "dialogue": [{"who": "polly", "at": "w2", "until": "w3"}]
}
```

1. Automatic coverage varies angles and push-ins, follows jumps from below and uses
   over-the-shoulder shots for selected conversations when spacing permits.
2. Explicit speak actions take priority. Otherwise attributed quotes or dialogue windows
   use the existing narration audio for mouth motion. Identify ambiguous speakers manually.
3. Emotional reactions can start with a brief intermediate face and timed blinks.
4. Automatic gestures favor context-appropriate choices outside each actor's recent history.
5. Eyes lead tracked head turns. Nervous characters can briefly look away.
6. Listener responses follow the speaker with staggered timing.
7. Jumps vary arm lead, airborne balance and landing compression with a damped recovery.
8. A listener can follow an offered item and look back at the giver. Stage actual transfers
   with give rather than relying on an inferred exchange.
9. The caption baseline minimizes overlap with projected heads across each cut.
10. Check and final export flag missed dialogue cues, repetitive angles or gestures and
    incomplete jumps alongside the existing staging checks.

Explicit choreography stays under author control with `manual_direction: true`.
Use the preview to inspect caption clearance, emotional intent, hand contact and dialogue.

### Segments on sets

`SEGMENTS = [(name, t0, t1, set_name, builder), ...]`. Each segment is one place and one beat group (0.9-8 s),
built fresh: actors, moves, shots and extras. Times in builders are absolute video seconds; `L(t)` makes them local.

### Sets (render/sets.py + render/sets_school.py; metadata in core/setinfo.py)

| set | use it for | surface | ambience |
|---|---|---|---|
| `school_hall` | inside school, lockers, between classes, running, fire drill | tile | hallway murmur |
| `school_hall_night` | same hallway after hours (lights off, moonlight, exit signs) | tile | hallway murmur |
| `cafeteria` | lunch, lunch lady, food | tile | hallway murmur |
| `classroom` | lessons, teacher at the blackboard (−y wall), kids at desks (`sit` on `desk1`..`desk12`, teacher `teacher_chair`), tests | tile | hallway murmur |
| `school_front` | walking to school, sidewalk, bus, outside the school, street | concrete | street |
| `driveway` | home: house, front yard, driveway, mornings, family | concrete/grass | suburb |
| `bedroom` | at home inside, mirror, getting ready, alone | wood/carpet | house |
| `park` | park, playground, weekend | grass/path | park |
| `baseplate` / `baseplate_night` | abstract Roblox world, rule explainers | grass | park / night |

- Coordinates are in studs. Actors stay near the origin, inside `setinfo.get(set)["stage"]`. The default camera sits
  on the +y side.
- In `school_front` the road and the school are behind the actors (−y). In `school_hall` the hallway runs along x,
  with lockers at y = ±7.7.
- Indoor sets cut away any wall the camera is behind, so every shot angle works inside.

### Background life (moves/crowd.py)

```python
life(S, walkers=4, groups=2, seed=11, keep_out=(x0, y0, x1, y1))   # helper in story.py
crowd.walkers(S, 0, S.duration, n=8, gait="scurry", speed=7.0)     # fire drill
```

- Walkers use the set's lanes. Front-lane walkers start away from the action and walk away from it, so they never
  block the hero.
- Groups idle at the set's spots: they breathe, look around and gesture.
- Use a different seed per segment.

### Prop library (real props, 2026-11-19)

Never use a coloured box for an object the line names. Real props live in `render/proplib.py` (geometry: chunky,
bevelled, Roblox-style) and `core/propinfo.py` (sizes, which can be held, furniture surfaces per set).

- Place: `"props": [{"prop": "cookie_jar", "on": "dining_table", "x": 2}]` (sits on the table top) or
  `{"prop": "lamp_broken", "name": "lamp", "pos": [x, y, z], "yaw": 25}`. `name` is the word the line uses.
- Hold: `{"who": "leo", "do": "hold", "item": "controller", "at": "w2", "until": "w9"}` puts it in the right hand
  with the classic Roblox tool hold (arm out front). `"arm": "down"` keeps the arm at the side.
- Frame it: a shot `"on": ["leo", "prop:controller"]` or `"on": "prop:night-lights"`. `check` fails a prop the line
  names that is never clearly in frame (PROP).
- Have: controller, mug, knife, soda, toothbrush, ticket, key, remote, cookie, pizza_slice, homework, tray (hand);
  lamp, lamp_broken, mud, cookie_jar, plates_broken, plate_stack, pizza_box, nest, night_light, homework_desk,
  console (TV + game), skateboard, bike, swing_set, bleachers, stairs (placed).
- Add one: a builder in proplib.py + a size line in propinfo.py, then check it with
  `HANDS=1 python bounce/run.py bounce/scenes/proptest.py --fps 24 --sheet-only` (hand items) or without HANDS (all).
- Wear (2026-12-15, upgrade 5): `"wear": {"noir": ["speed_dial", {"prop": "off_switch", "state": "broken"}]}`
  in a beat (or top-level in plan.json for every beat; a beat's `wear` replaces it per actor) puts a wearable
  on the body all beat: `speed_dial` on the belt (dict entry `"value": 0..10` moves the needle),
  `off_switch` on the neck (`"state": "on"|"off"|"broken"` moves the lever + lamp). Optional `"show"`/`"hide"`
  (`"wN"`) windows. Attach points: `propinfo.wear_point`; new wearables = builder in proplib.py +
  `wear="belt"|"neck"` in propinfo.py.
- Keep props off walls by ~0.8 studs (the wall is thick) and above rugs (z 0.1).

### Using the set: actions (2026-11-19)

Characters use the furniture and do the thing the line says, instead of standing in a line-up:

| verb | plan.json | notes |
|---|---|---|
| sit | `{"do": "sit", "on": "chair3"}` | seats in `core/propinfo.py` SEATS: dining_room chair1-5 (behind the table), park bench1-4, school_front bench, bedroom bed (edge); `"floor"`; `"swing1"`/`"swing2"` on a swing_set prop in the beat (hands go up on the chains) |
| stand | `{"do": "stand"}` | gets up from sitting |
| lie / sleep | `{"do": "sleep", "on": "bed"}` or `{"do": "lie", "x", "y", "z", "yaw"}` | on the back; sleep adds the closed-eye `sleep` face and breathing |
| eat | `{"do": "eat", "item": "cookie", "until": "w9"}` | hand to mouth, repeated |
| ride | `{"do": "ride", "to": [x, y], "until": "w9"}` | pedals a library bike that follows him |
| give | `{"do": "give", "to": "mia", "item": "pizza_slice"}` | they turn to each other, the item changes hands |
| hold | `{"do": "hold", "item": "controller"}` | classic Roblox tool hold (see Prop library) |

Also automatic now: everyone in a beat gets a small always-on drift (no statues between actions), and a held
reaction `pose` relaxes back to rest after ~1.6 s unless the next action comes first (`"keep": true` holds it,
`"hold": s` changes the time). New face: `sleep`. Test them with
`SET=dining_room|bedroom|park python bounce/run.py bounce/scenes/actiontest.py --fps 24 --sheet-only`.

### Moving props

`bus_pass(S, t_mid)` drives a school bus along the road behind the action, with its sound. Any converted Roblox
model can be a prop: `S.props.append(dict(kind="model", id=..., pos=..., yaw=..., path=[(t, x, y, yaw), ...]))`.
Preview models with `python bounce/tools/model_preview.py out.png <id> ...`; the catalogue is in
`assets/models/*/model.json`.

### Sound in the story

Only the accents go in the story: `sfx(S, t, "sparkle" | "ding" | "boing" | "rise" | "thud" | "fire_alarm", gain, dur=None)`.

Footsteps, falls, landings, cloth, whooshes at place changes and ambience are automatic (`tools/foley.py`). They
come from the baked events (`step`, `impact`, `land`, `takeoff`, `flop`, `up`, `sit`), the surface under each
actor and the distance to the camera.

### Automatic protections (built in, nothing to write)

- **Cutaways:** inside rooms, any wall (with everything mounted on it) and the ceiling are hidden on frames where
  the camera is behind them. Floors and ceilings run past the walls, so wide shots never see the void.
- **Occluders:** free-standing props (tables, benches, lamps, bins, vending machines; `place(..., occ=True)`) are
  hidden on frames where they stand between the camera and the shot's subject.
- **Extras:** an extra within 5.5 studs of the lens, or inside the view, nearer than the subject and within
  10 studs, is hidden for those frames (`anim._hide_blocking_extras`). Foley skips hidden extras.
- **First frame:** a segment's first shot is clamped to t = 0, so frame 1 never shows the default camera.

### Staging lessons (from the "fall for you" video)

- Mirrors: EEVEE planar reflections did not work here. Do the film trick instead: a side shot as he walks up to
  the mirror, then the reverse shot from inside the mirror (camera behind the cut-away wall, he points at us).
- Counters and tables hide people behind them. Put the lunch lady in front of the serving line.
- A slide or a run toward a low camera fills the lens. Shoot slides from the side (az ~100).
- Moving vehicles: time a pass for shots whose camera is on the +y side; never during a high wide shot that
  hangs over the road.
- Pick props with `tools/model_preview.py`. Many catalogue "rooms" are closed boxes, so build interiors.

### v3 rules (review 2026-11-18): apply to every video

- **Roblox clothing:** actors render from `assets/avatars_classic/<name>` (real catalogue shirts/pants, built by
  `tools/classic_cast.py`) when it exists; painted outfits only as a fallback (`PAINTED=1` forces them).
  New cast members get classic clothing too.
- **Textured ground:** lawns, sidewalks and roads use `sets.grass_mat / concrete_mat / asphalt_mat` (CC0 ambientCG
  textures in `assets/textures`, tinted to Roblox greens and greys). Never flat noise for ground.
- **Collisions:** run `S.collisions()` on every segment before rendering and fix every pair it reports. Falls need
  their body length (~5 studs) clear in the fall direction. Side-by-side falls need about 5 studs between them.
  Someone helping a fallen person stands ~6 studs from the faller's start mark.
- **Vehicles:** use the procedural `school_bus()` (sets_school), not catalogue vehicle models (they render broken).
  Before using any other catalogue model, check it with `tools/model_preview.py`.
- **Signs:** keep window sills, trims and other boxes out of the area in front of text.
- **Dark scenes:** night looks must keep faces readable (hall_night: ambient 0.9, lights 0.4).
- **Sound balance:** effects calibrated to peak about 5 dB over the voice RMS. Footsteps are light (walk 0.14), the
  music bed is 21 dB under the voice, ambience 26-34 dB under. Effects support the voice and never compete with it.

### Plan features added for cold_turkey (2026-11-18)

- **Turkeys / creatures:** `"turkeys": [{"id", "at": [x, y, yaw] | actor, "walk": [["w4", x, y]], "speed",
  "pecks": ["w9"], "z", "trail": actor}]`. Verbs `turkey` (the person poofs into it) and `unturkey` (they pop back).
  `trail` glues the creature to an actor's path, which is how the hook's poof-mid-sprint works.
- **Spot shots:** `"on": {"x", "y", "yaw"}` frames a place or creature (an invisible stand-in). Spot shots are never
  "close".
- **Box props:** `"props": [{"pos", "size", "color"}]` (pizza box, mug, homework).
- **`loop` verb:** a repeated arm motion (sharpening, stirring).
- **Moving props hide per frame** whenever they would block the lens or the subject (`sets.MOVERS`), like extras.
- **Extras never wear a cast member's avatar.**
- **Saved sets now:** north_pole, dining_room (Thanksgiving table with the ham). The bedroom has a beanbag.

### Follower crowds (followers video, 2026-11-18)

`"followers": [{"leader": "jax", "n": 28, "cols": 4, "gap": 2.2, "back": 2.6, "row": 2.3, "gait": "walk"|"run",
"appear": "w13", "appear_step": 0.03, "leave": "w14", "leave_step": 0.07, "loop": "scrub", "loop_at": "w5"}]`.

- A block of extras stands behind the leader. They walk where he walks, pop in on a cue (`appear`), copy an action
  (`loop`), or turn around one by one and leave (`leave`).
- Keep n at 40 or fewer per beat (render time). A high wide shot sells "hundreds".
- Pigeons: a turkey with `"style": "pigeon", "scale": 0.35`.

### Translated versions (dubs)

1. Make `bounce/clips/<name>_<lang>/beats_<lang>.json`: a list with the translation of every plan.json beat, in the
   same order. Translate per beat. Keep it tight, because Spanish runs about 25 % longer when spoken.
2. Record the translated narration (same narrator) to `audio/vo_raw.mp3`, or let `make_video.py dub` make it.
3. Run `python bounce/tools/dub.py bounce/clips/<name> bounce/clips/<name>_<lang> --lang es --retime --target <s>`.
   This tightens pauses, applies a mild speed-up, times every word with faster-whisper, and re-stages the plan on
   the new words (every "wN" maps to the matching translated word).
4. Run `python make_video.py check` and then `final` on the new clip. Captions come out in the new language
   (Fredoka covers accents, and ¿ ¡ are stripped).

Without `--retime`, dub.py keeps the original frames and squeezes the dub into the original cuts. Only use that when
the translation runs within about 15 % of the original length.

### selfie_pound additions (2026-11-18)

- **No phasing (rule):** nothing may pop in or out mid-shot. Extras, occluding props and moving creatures that
  would block a shot are hidden for that WHOLE shot, so changes only happen on cuts (`fr["cut"]` in the bake,
  `sets.precompute_shot_hides`). Story-driven pop-ins (poofs, appear) still use a sparkle so they read as magic.
- **Line of sight:** every plan shot checks whether another cast member stands between the lens and the subject
  and rotates the angle (+-45, +-90, +-135 degrees) until it's clear. Facing pairs never show the back of a head.
- **Verbs:**
  - `sink` (`to` depth in studs, or `by`): heavy characters sink into the floor. A 4th value in `place` starts them
    already sunk.
  - `selfie` (arm up, flash, shutter; `sink` per snap).
  - `photo` (camera to the eye, flash; the `target` rises by `lift`).
- **Characters:** 26 in catalogue clothing. New this video: remy, tess, skye, rosa, milo, ivy, dex. Milo, ivy and dex
  also join the crowd pool. Reuse a few familiar faces per video, but give every new story its own leads.

### Hand props and belly (2026-11-18)

- `selfie` puts a phone in the right hand around the snap. `photo` does the same with a camera. Use
  `{"do": "hold", "item": "phone"|"camera", "at", "until"}` to keep one in hand for a whole beat.
  These come from the bake's `held` field and are built in blender_render.
- Belly: `sink` also sets a girth (sink depth / 2.6, so full at 2.6 studs), and the renderer widens a copy of the
  torso (same shirt texture) to match. It slims back down as the character rises. Limbs and head are untouched.

- **Holes (rule):** nobody may go into the floor invisibly. Anyone below floor level stands in a visible pit
  (a dark hole and cracked chunks around the rim). It follows them and grows with depth.

### Cooties kit: bugs, flying, new verbs, sets (2026-11-19)

Built for the "cooties" video; reusable for any creature or transformation premise.

- **Bug stages on a person** (rendered on their own body): `{"who": "lily", "do": "bug", "to": 1|2|3, "dur"}`.
  0-1: green spots climb from the left arm over the torso and legs to the head (over `dur`, default 0.9 s);
  2: antennae pop out; 3: buzzing wings. `{"do": "cure"}` clears everything at once (sparkle) and lands a flyer.
  Start a beat already infected with `"bugs": {"lily": 2}`.
- **Flying:** `{"do": "fly", "h": 5}` hovers at that height with a buzz bob; `{"do": "land"}`. Start a beat in
  the air with `"flying": {"fogg": 5}`. Pair with bug stage 3 for wings.
- **Bug creatures** (`render/creatures.py`), through the turkey system (`"turkeys": [...]` + `turkey`/`unturkey`
  verbs to poof a person into one and back): styles `beetle` (`"beetle:#ef4444"` = wearing a cap in that colour),
  `ladybug` (`"ladybug:sash"` = the mayor), `firefly` (glowing tail, flapping wings; use `"z"` or `"hover"`),
  `cootie` (small bug; scale 0.3-0.5 for swarms), `queen` (the Cootie Queen, scale 3.5-4.5). Extra keys:
  `"z_keys": [["w3", -14], ["w5", 0]]` (rise out of the ground / dive), `"scale_keys": [["w9", 1], ["w11", 0.2]]`
  (shrink / grow), `"hover": 0.3` (bob). Wings flap automatically.
- **New verbs:** `hug` (`"to"`), `high_five` (`"to"`, slap + sparkle), `draw` (`"on"` a person, marker in hand,
  small circles; pair with `cure` on the target), `scoop` (`"target"`: lifts a person into his arms).
- **New props:** marker, key, pool_noodle, oven_mitt, mailbag (hand); microphone, soccer_ball, cereal_bowl, wedding_arch,
  rocking_chair, shelf_photo, sandbox, slide, jungle_gym, exam_bed, medical_cabinet (placed).
- **New sets:** `playground` (night by default; sandbox at (0, -10) right behind the stage, slide, jungle gym,
  swings, fence, lamps; `"look": "day"` for daytime) and `doctor_office` (exam bed, cabinet, eye and height charts).
- **New cast:** grandma, doctor, fogg (Mr. Fogg the mailman).
- **Checks:** `picture_words.json` knows spots, antennae, wings, beetle, ladybug, firefly, bug/cooties, queen,
  marker, draw, high-five, fly, sandbox, doctor, wedding, noodles, mitts, tv, announcements, soccer, breakfast.
- **Tests:** `python bounce/run.py bounce/scenes/bugtest.py --fps 24 --sheet-only` (stages + every bug);
  `ONLY=marker,sandbox python bounce/run.py bounce/scenes/proptest.py --fps 24 --sheet-only` (any props).

### Maze kit: maze sets, the Gatekeeper, moving walls (2026-11-20)

Built for "the maze". Shared pieces live in `render/maze_kit.py` (36-stud block-stone
walls with ivy, a real random grid maze, lanterns, moon fills, houses, the tiny door wall).
- **Sets** (all saved in `render/setlib/`):
  - `maze_gate`: the town plaza at the great gate. Start line at y -6. Looks day, `dusk`, night.
  - `maze_hall`: a long hall along y, 20 wide, with corners at left y -36..-24 and right y 20..32. Night by default.
    The side walls are cutaways.
  - `maze_deadend`: the hall stops at the outer wall, which holds the tiny door and a NO RUNNING plaque.
  - `maze_exit`: outside the wall at sunrise (dusk look), with a pizza shop. Its open window at x 11..17 shows a
    person standing at (14, -3.6).
  - `maze_aerial`: the town ringed by the maze.
  - `map_room`: desk (`"on": "desk"`), seat `chair`, map stacks.
- **New look** `dusk`: an orange-pink sky and a low warm sun (LOOKS in sets.py). Any look can now set `sky` and
  `clouds` colour stops.
- **The Gatekeeper**: creature style `gatekeeper[:reach|:wide][:red]` in a beat's `turkeys`.
  - Use scale 3.2, which makes it about 23 studs tall and fits a 20-wide hall. At scale 4 its arms vanish into the
    walls.
  - To change pose or eye colour, swap variants with show/hide.
  - `walk` moves it; `pecks` makes it lean down (the sniff).
  - Frame it with spot shots (`"on": {"x", "y"}`) or on the kid with the giant behind. Never use `wide` on the
    giant box from the side: the camera ends up inside a wall.
- **Props**:
  - `maze_door`: a gate leaf. It slides from x ±10.6 to ±3.7 at y -15.5.
  - `maze_slab`: a moving wall segment.
  - `door_leaf`: hinged at its x 0 edge. Swing it with a path yaw of -100.
  - The rest: `statue_broken`, `puddle`, `fallen_slab`, `map_paper` (hand), `map_stack`, `map_pile`,
    `pizza_box_open` (hand), `finish_ribbon`.
  - Every prop takes a `path` of `[t, x, y, yaw, z, pitch]`. Use it for throws, slides and swings.
- **Verb** `rock_race`: `{"to": [x, y], "dur": 3}`. The person sits in a rocking chair that rocks itself along.
- **Aerial**: add a beat `"frames": [{"name": "maze_ring", "pos": [0, 0, 0], "size": [470, 470, 36]}]`. It is an
  invisible framing box. Shoot it with `{"on": "prop:maze_ring", "size": "wide", "height": "top"}`.
- **Cast**: `gary` (long grey beard) and `pizza_guy` (red cap, beard).
- **Test**: `python bounce/run.py bounce/scenes/gktest.py ...` renders the Gatekeeper.

## 4. Render

Follow [Render V46–V55](RENDER55.md). Run hardware and optimize before production. Estimate after alignment. Resolve check findings and complete visual inspection of the preview before final export.

```sh
python make_video.py estimate <name>
python make_video.py check <name>
python make_video.py preview <name>
python make_video.py final <name>
python make_video.py post <name>    # optional reassembly from valid final segments
```

Steps, in order:

1. Render the segments in parallel.
2. Join them.
3. Apply the vivid grade.
4. Generate foley and ambience.
5. Add one-word captions.
6. Mix: voice, music (`MUSIC_DB`), effects, ambience; -14 LUFS.
7. Write `out.mp4` and contact sheets.

The raw segment frames stay in `segs/` without grading or captions, so the look and the captions can change without
re-rendering.

## 5. Check before delivering

**The picture shows what the line says (rule 2026-11-19).** Every object, place and action a line names is on
screen in that line's shots, used the way the line says: the controller is in his hand, he is on the swing, the bike
goes down the stairs. A stand-in (a coloured box, the wrong place, a generic fall, someone standing with arms out)
does not count. Crowd sizes are the exception: "three thousand" only needs to look like a lot. Background:
the review of earlier videos.

`python make_video.py check <name>` now enforces it, together with the camera and collision problems from that review:

| tag | what it means | fix |
|---|---|---|
| PICTURE | the line names a word from `core/picture_words.json` and the beat stages none of its evidence | stage it (set, named prop, `hold` item, verb, face, creature); if it can't be built, rewrite the line BEFORE voicing. A beat may waive a word with `"not_shown": {"word": "why"}` (e.g. "the remote went missing"); every waiver is printed for the user |
| BACK | the subject's face is turned more than 80 deg from the lens | turn the subject toward the camera or move the camera (`waz` in front of the face) |
| BLOCK | a cast member or a box prop is between the lens and a subject | move the camera or the blocker |
| INSIDE | the camera is inside a body or prop | move the camera |
| EDGE / TINY | head out of frame or at the edge / subject under 12 % of the frame height | tighter size, recentre |
| CLIP | extras, crowd members or creatures pass through someone | spread the crowd (`gap`, `row`), move the creature |

Name props in `plan.json` (`"name": "lamp"`) so the check can see them; a named plain box is reported as a
placeholder. `preview` also runs `tools/frame_qc.py`, which flags frames that are almost one flat colour (the camera
inside a wall or counter). Then:

- Look at the contact sheets (`sheet_*.jpg`). Check that every shot shows the place the line names, that extras
  never block the hero, that no camera sits inside a wall or prop, and that the bus and other moving props read.
- Check `sfx.json` and `amb.json` exist. Run `ffprobe` on `out.mp4` and confirm 1080x1920, 24 fps, the right
  duration and an audio stream.
- Complete the upload package's title, description, and tags, and include them with its file link in the handoff.
- You cannot hear the audio: say so, and list what was placed.

## 6. Assets added for this pipeline

| path | what |
|---|---|
| `assets/sfx/` | 141 sounds: CC0 Kenney packs and BigSoundBank. See `LICENSES.md`; rebuild with `tools/build_sfx_lib.py`. |
| `assets/fonts/Fredoka-var.ttf` | Caption font (OFL, Google Fonts). |
| `bounce/clips/<name>/audio/music.(wav|mp3)` | Optional. Your own instrumental. Without one, a soft synth bed is made automatically. |

## 7. Translated versions (dubs)

A dub reuses the finished clip's staging and its music (never regenerate the music). Make `bounce/clips/<name>_es/`
with `beats_es.json`: `{"source": "<name>", "lang": "es", "signs": {"3 DAYS": "3 DÍAS"}, "beats": [one translated line
per source beat]}`. Put the same narrator's translated voice at `audio/vo_raw.mp3` (or pick a voice that speaks that language in
settings.json, e.g. edge `es-MX-JorgeNeural`; dubs also need `pip install faster-whisper`), then:

    python make_video.py dub <name>_es      # tidy voice, align words (faster-whisper), stretch the staging per beat
    python make_video.py check <name>_es    # stretched beats can break the 3 s shot limit or end a hug early: fix in
    python make_video.py final <name>_es    # <name>_es/plan.json (a copy; the source stays as it was)

Captions come from `captions.json` (the spoken language); `timings.json` keeps the source words so every `wN` still
lands in its beat. Spanish runs ~15 % longer than English: expect the 1.25x speed cap.

## Acting upgrades (2026-12-16)
New plan verbs: push/grab_pull/slap (target, contact touches + receiver recoil/stagger),
recoil, tremble (until), celebrate, cry, laugh, squash (amount), look_at (target/xy),
blink (on). Plan "continuity": true inherits place/face across beats; teleport >3 studs
same set warns. Squash & stretch: root.squash channel, volume-preserving in renderer,
auto on fall/jump/shock. Blink periodic in bake (plan/beat "blink": false disables),
gaze baked from look_at. Anticipation counter-move before walk/run launch
("anticipate": false disables), held/worn props lag in renderer. Staging warnings
(sign budget 0.4/beat, repeated pose, jump/wave overuse, face-swap without body)
are warnings only, never hard failures. See AUDIT-ACTING.md + town-story-acting skill.

## Animasi natural (2026-12-16)
Plan `"anim_style": "natural"` mengaktifkan gait lambat berbobot (walk ~4,8 stud/dtk cruise,
bob 0,10, weight-shift roll 6°, counter-twist 8°, head stabilisation), turn pivot-step
(180° ~0,48 dtk), pose flow 5 frame (snap tetap via `"snap": true` per verb pose),
shot otomatis medium/close saja, dan continuity default hidup. Tanpa flag = legacy bounce
lama, klip lama tidak berubah. Env `TOWN_ANIM_STYLE=legacy|natural` menimpa plan untuk
render pembanding klip yang sama. Pose emosi bernama: happy joyful sad angry scared proud
shy excited nervous tired surprised confident curious embarrassed.

## Cinematic V16–V25

Gunakan [panduan modul dan QC](CINEMATIC.md) untuk setiap produksi. Semua modul aktif otomatis tanpa flag tambahan. Ikuti prosedur pemeriksaan lama dan tinjau juga `V25 REVIEW`, `studio.html`, serta bagian `v25` pada `visual_review.json`.
