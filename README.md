# Manipula & XIAODAI · DJ Studio

**A DJ and an AI agent work on the same local timeline.** The DJ cuts clips and marks what sounds off in [Mixroom v1.4](DJ_Workbench/README.md). The agent uses the [DJ Studio skill](.agents/skills/edm-dj-producer/SKILL.md) to inspect those edits and prepare alternatives. The DJ listens, chooses what stays and gives the next round of feedback.

> Keep the beat. Let the singer finish.

At **00:08**, the backing changes from A to B. The drums keep playing. Singer A has two seconds left, so singer B waits until **00:10.250**. The yellow marker covers the whole handoff.

![Mixroom timeline showing the backing change at 8 seconds, a continuous drum track and two staggered vocal clips](docs/mixroom-review.png)

*Mixroom running locally with test signals. The editor, agent instructions and listening interface are in Chinese.*

## How we review a transition

1. **The DJ marks the moment.** Drag across the ruler and choose **标记选区** to flag a fixed time range. To follow a clip as it moves or gets trimmed, select it and press **Shift + F**. Add a listening note and wait for the saved revision number.
2. **The agent reads the edits.** Give the agent the project name and the last revision you reviewed together. It can read the saved markers and see what you changed by hand. Ask it to check the original phrase, the isolated vocal and the mix before proposing a fix.
3. **Compare one change by ear.** In this example, keep both vocal clips and the drums in place. Try changing the backing at 00:08, then try it after the last word. [Compare the two edits at matched loudness](#run-a-standalone-listening-test) and listen for both the final syllable and the next downbeat.
4. **The DJ decides.** Click **回听** to loop the marked passage with up to three seconds on either side. Resolve the note or reopen it. The agent checks similar transitions and [records what worked](#close-the-loop) for the next session. Only the listener can approve the final mix.

## Open Mixroom

On macOS with Python 3.10+, double-click [打开多轨工作台.command](打开多轨工作台.command) or run `python3 -B DJ_Workbench/server.py launch --open` from the project root. Open the library in Chrome, create a project and drop in aligned stems. You can split and trim clips, adjust levels and fades, or search for a saved session. The server keeps running when you close Terminal. Run the launcher again after restarting your Mac.

Run your coding agent separately in the same project folder. A marker saves a note for the agent to read when you ask it to continue. To inspect the handoff yourself, replace `demo` with the project ID after `#` in the editor URL and `1` with the earlier revision number.

```sh
python3 -B DJ_Workbench/server.py markers --project demo
python3 -B DJ_Workbench/server.py diff --project demo --revision 1
```

Both commands are read-only. See the [workbench guide](DJ_Workbench/README.md#两端协作) for editing and handling conflicts. Back up the entire `.dj-private/MixRoom` directory separately to keep your audio, projects and revision history. The public repository contains the tools and examples.

## Making a remix, DJ edit or mashup

Start with the instrumental. Map tempo, groove changes and peak beats, then listen through each peak with the vocals muted. Choose complete lines that support the arrangement and fit their accents to the local beat map while keeping pickups and releases intact.

The default sound pairs hard-hitting drums and bass with an intimate vocal or melodic detail. Use space, changes in tone and shifts in distance to give the music room to breathe. [Listen through the peak](.agents/skills/edm-dj-producer/references/music.md#力量和留白) to hear what carries the emotion as the arrangement opens up.

## Quick start

From the project root with Python 3.10+ and FFmpeg including ffprobe on PATH, run

```sh
skill=.agents/skills/edm-dj-producer
dj="$skill/scripts/dj.py"
python3 -B "$dj" start
python3 -B "$dj" plan "$skill/references/example.json"
python3 -B "$dj" plan "$skill/references/duo.json"
python3 -B "$dj" plan "$skill/references/trio.json"
python3 -B "$dj" plan "$skill/references/exchanges.json"
python3 -B "$dj" plan "$skill/references/returns.json"
python3 -B "$dj" plan "$skill/references/rebuild.json"
python3 -B "$dj" plan "$skill/references/groove.json"
python3 -B "$dj" plan "$skill/references/arrangement.json"
python3 -B "$dj" plan "$skill/references/answers.json"
python3 -B "$skill/scripts/test_dj.py"
```

Edit a local copy of the [cue sheet](.agents/skills/edm-dj-producer/references/example.json). Times are seconds. Mark audible conditions using the first value of each [strategy](.agents/skills/edm-dj-producer/references/strategies.json). The planner uses your annotations and retrieves relevant past decisions. Confirm downbeats, key and hook placement by ear.

### Vocal and backing changes

Use the [listening guide](.agents/skills/edm-dj-producer/references/exchanges.md) and [practice arrangement](.agents/skills/edm-dj-producer/references/exchanges.json) to mark complete vocal phrases, the first sign of the new backing, the bass handoff and the landing separately. The planner reports gaps and overlaps. Try the new accompaniment under the outgoing singer, or bring the incoming singer into the old build. For call and response, establish the gap first, trade full lines, then listen again with the last reply muted.

For overlapping voices, mark moving lyrics and sustained vowels inside whole phrases using `exchange.articulation`. The example at 28 and 32 seconds shows a reply that carries the next entrance. The planner flags simultaneous words and linked replies for listening. Compare the return against a single answer and keep the breaths intact.

If the next singer seems closer, print aligned mix, lead vocal and backing WAVs with their original fader levels. Run `python3 -B "$dj" balance mix.wav voice.wav bed.wav --starts 0 8 16 --length 4` to compare equal windows. Listen to the original sequence before adjusting any gain. The report has no loudness target.

For a different ending, compare complete takes of the same line with the backing held fixed (`retake`). When a short reply disappears under a synth, let the lead step aside and listen for both the beat and the singer (`trade`). The [reply guide](.agents/skills/edm-dj-producer/references/answers.md) and [example](.agents/skills/edm-dj-producer/references/answers.json) show how to mark each occurrence. Run `python3 -B "$dj" answers card.json mix.mp3 voice.wav bed.wav --before old.mp3 old-voice.wav old-bed.wav` on aligned tracks for per-note and per-beat measurements. Keep the decisions and their listening comparisons separate.

For a new session, request `--require split weave` on the music command when testing both. Keep different audio pairs for the two decisions. An annotated seam using one of these techniques needs a listening trial and the corresponding comparison at audit. These checks preserve the 1.4 session format.

## Change the singer on the second pass or bring back the opening

Use the [listening guide](.agents/skills/edm-dj-producer/references/returns.md) and [practice card](.agents/skills/edm-dj-producer/references/returns.json) to line up two matching musical landmarks. Keep the backing steady, place the new singer’s stressed syllable and preserve the pickup. Try muting the first reply. For a closing callback, compare the original ending, the opening motif alone and the motif followed by its original singer. Let the final singer finish the line.

Select `recast` or `bookend` as the main strategy where needed. To prepare both listening tests on a new session, use `--require recast bookend` on the music command. Keep a separate audio comparison for each technique. For each selected return, log the two actual times, song names and listening result in `qa.json` under `music.returns`, or explain why you removed it. The draft tracklist includes retained returns.

## Rebuild a synth part or score a new backing

Start with the [listening guide](.agents/skills/edm-dj-producer/references/rebuild.md) and the [two-bar exercise](.agents/skills/edm-dj-producer/references/rebuild.json). Run from the project root using the variables above. Choose new output folders for each take.

```sh
study=.dj-private/synth-study
python3 -B "$dj" sketch "$skill/references/rebuild.json" "$study"
python3 -B "$dj" compare --blind .dj-private/attack "$study/plain.wav" "$study/patch.wav"
```

The exercise writes ten aligned WAV files from notes alone. Compare the attack, playing dynamics, room and reply one at a time. Repeat the chosen experiment on real material for the project audit. The optional `landing` calculation proposes whole bars for an intact pickup at a constant tempo. Confirm the result against the actual voices.

## Preview the hook, shape the offbeat and time a vocal

Read the [Clarity listening notes and arrangement guide](.agents/skills/edm-dj-producer/references/groove.md). Generate an original eight-bar study in a new folder.

```sh
python3 -B "$dj" groove "$skill/references/groove.json" .dj-private/groove-01
```

Compare `hidden` with `hint` for early exposure to the hook, `hint` with `gaps` for shorter notes between kicks, and `gaps` with `push` for one displaced keyboard accent over the same beat. Solo `bed` and `bright` to check the rests. The exercise uses synthesized notes throughout. Test the actual voice separately, including its breath, consonants and final release.

On a production card, `groove` calculates the dry gap before the next beat and `retime` maps five source landmarks to a constant target tempo. Mark the chosen method with `main` and its matching tag. Each of `motif`, `offbeat` and `ride` needs its own comparison from the actual project when selected.

## Listen through the handover

Use the [arrangement guide](.agents/skills/edm-dj-producer/references/arrangement.md) and [example card](.agents/skills/edm-dj-producer/references/arrangement.json) to check the exact remix, trace a keyboard phrase or compare keeping the keys with clearing a lead response. Include the previous delivery in each listening round. Start one line early and play through the next complete line.

For a proposed kick return, add `drop_window` to a `flat_drop` cue with `kickreturn` timing. Enter `handoff` and `phrase_end` in seconds on the current mix timeline. When the next part takes over before the phrase can finish, the planner suggests keeping the groove going. Your selected `main` still determines which comparison to document.

## Arrange and review a full mix

Read the [production workflow](.agents/skills/edm-dj-producer/SKILL.md) and [evidence formats](.agents/skills/edm-dj-producer/references/gates.md). Preserve signature overlaps, audition the surrounding source phrases and compare different arrangements. Try borrowing an instrumental, moving the incoming vocal or synthesizing a rhythmic pickup. Include the entire transition and four bars on each side when judging it.

With a prepared local task folder and cut index, build a mono listening page. Use original stems for production.

```sh
task=.dj-private/Session
python3 -B "$dj" context "$task" .dj-private/cuts.json .dj-private/Listening
```

For full mixes, run the gates in order. Prepare the required evidence before each step. Use `--blind` on compare or make and record numbered listening notes before the listen gate reveals the mapping. Check related issues across the entire arrangement and compare corrections against the previous audio before rendering. Recheck the actual master. Passing evidence checks does not certify musical quality or imply listener approval.

```text
prep → design → trials → listen → review → audit → render → qa → close
```

## Listen inside each section

For a [single-track remix](.agents/skills/edm-dj-producer/references/remix.md), assign an ID to each musical section. Compare two arrangements, identify the hook to keep and audition a new part against the original and a version with that part muted. Give the last note and any effects time to decay within the requested duration.

Use the [section review guide](.agents/skills/edm-dj-producer/references/music.md) to compare the earliest demo with the same phrase in the new mix, even if it moved. Pick both start times by ear. This example compares 12 seconds beginning at 3.5 and 95.25 seconds. The command resamples both excerpts and matches their loudness. It leaves source audio untouched.

```sh
python3 -B "$dj" match .dj-private/Hook 12 demo.wav 3.5 mix.wav 95.25
# After creating the session scope, select only the trials this project needs.
python3 -B "$dj" music "$task" --refs .dj-private/demos.json --require weave bridge mute outside
```

The optional demo index maps section IDs to audio paths. For this example, compare a vocal handoff with a clean entrance, a third-song bridge with a direct transition, and a suspect added layer with its muted version. Audition material beyond the original pool and record the source and decision. Keep the simplest treatment that works. Reconsider an unchanged solo after four to six sung lines and let a strong phrase finish. Record the intro, ending and each section in music.json before audit. Recheck those decisions against actual master timestamps in qa.json. The private audio and listening notes stay local.

## Check timing and delivery

Record transition feedback in `scope.focus` and problems inside a section in `scope.inside`. When a revision changes the duration, find the original lyric or drum hit in the new audio and check the new transition separately. Compare the length of each main section with the previous edit, excluding standalone bridges.

Pair the same beat in the reference and the edit near the start, middle and end. Save the times in seconds, for example `[[0,0.080],[4,4.095],[8,8.110]]`. These hits land 80, 95 and 110 ms late. Check for doubled drums, a missing last beat, a constant offset or growing drift. Keep deliberate pickups and swing. The timing command reports offsets without moving the audio.

```sh
python3 -B "$dj" timing .dj-private/pairs.json
python3 -B "$dj" verify master.wav listen.mp3 --frames 5292000 --copy deliver.mp3
```

Take the expected frame count from the arrangement including its tail. The example uses 120 seconds at 44.1 kHz. Omit `--copy` when auditioning the exact file for delivery. The verifier decodes both files to the end. Record actual listening intervals in `qa.delivery.windows` and listen through the last note. The close step compares the delivery file with the audition by SHA-256. Deliver MP3 by default and keep the master local.

Check the loudness and true peak reported for the encoded file. If the peak exceeds 0 dBTP, leave more headroom in the master, encode again and audition the replacement. After closing a mix, draft the listening guide with the command below. Verify the song titles and section times against the actual release and include them with the MP3.

```sh
python3 -B "$dj" tracklist "$task"
```

## Add synchronized lyrics on request

Keep the approved MP3 intact. Follow the [bilingual lyrics guide](.agents/skills/edm-dj-producer/references/lyrics.md) to time each phrase against the actual mix. Set `lines` to the private cue JSON and `new_mp3` to an unused path. Check seeking and playback in the intended player before reporting compatibility.

```sh
python3 -B "$dj" lyrics "$task" "$lines" "$new_mp3"
python3 -B "$dj" lyrics "$task" "$lines" "$new_mp3" --check
```

For a single-file offline player, test a renamed copy in an empty folder with the network off. Compare embedded audio and lyrics with the originals, then check seeking, silent gaps, song changes and replay on the intended device.

## Run a standalone listening test

Supply three aligned PCM WAV files of identical length, sample rate and channel count. Print the same MIDI phrase with two sounds, without the backing track. Trim the full test to the intended transition window.

```sh
python3 -B "$dj" make .dj-private/Test_v1.0 bed.wav old.wav new.wav
# Alternatively, compare existing full mixes
python3 -B "$dj" compare .dj-private/Test_v1.1 A.wav B.wav C.wav
```

Open index.html in the new folder. Switch by number, note the first recognizable beat or word, then reveal key.json. The make command renders the bed, the bed plus the old sound, and the bed plus a linear blend of both sounds. This blend approximates a timbre change. Design detailed synth automation separately. Outputs use a common loudness target with true-peak headroom. Existing output folders are protected.

## Close the loop

```sh
python3 -B "$dj" log "Demo v1.0 0:16 C" morph tested "Check the pickup with four bars on either side"
python3 -B "$dj" start
```

Use idea for proposals, tested for trials, revise for requested changes and accepted only for explicit approval. [Example listening notes](.agents/skills/edm-dj-producer/references/history.example.jsonl) illustrate the record format. Keep actual history, source files and audition folders under .dj-private/ on your own machine. Review files individually before sharing.

For a full mix explicitly approved by the listener, add `--release .dj-private/Session` to the `log` command with status `accepted`. This checks the closed session and records the release path and hash locally. The next `start` checks recent approved files. Keep later edits in separate sessions.

## Changelog

2026-12-31 · Published Mixroom v1.4 with point, range and clip markers, looped playback around a note, resolve and reopen controls, and a `markers` command for agents.

2026-12-20 · Mixroom v1.3 adds a searchable project library, multi-file project creation, save checks when switching projects and a background launcher.

2026-12-19 · Mixroom v1.2 adds the local multitrack editor, with draggable clip boundaries, explicit delete buttons, undo and revision checks.

2026-12-19 · v1.13 adds [vocal and accompaniment interval checks](.agents/skills/edm-dj-producer/references/music.md#人声与伴奏音程) to every listening pass before delivery. New full sessions require notes for each vocal source in the final mix.

2026-12-17 · v1.12 adds [five arrangement comparisons](.agents/skills/edm-dj-producer/references/arrangement.md) and optional phrase timing for kick returns. Each selected method carries its own listening evidence through design and review. Existing plan cards still work.

2026-12-17 · v1.11 adds [a delayed kick return](.agents/skills/edm-dj-producer/references/drop.md) to planning and listening checks. `DJ drop` renders an original eight-bar comparison with separate parts. The two mixes differ only in kick placement. Existing arrangements keep the v1.4 session format.

2026-12-17 · v1.10.2 puts instrumental design first in startup, arrangement planning and section reviews. The score and ride strategies now follow the backing track’s beat map. Existing sessions keep their original format.

2026-12-17 · v1.10.1 brings the shared sound into startup and section reviews. It reuses the existing hook, arc, layers and pulse fields and keeps the v1.4 session format.

2026-12-17 · v1.10 adds alternate vocal takes, short vocal and synth replies, and checks for beat support and masking. See the [arrangement exercise](.agents/skills/edm-dj-producer/references/answers.md).

2026-12-16 · v1.9 adds synth motif previews, offbeat rests, vocal timing trials and an eight-bar exercise.

2026-12-16 · v1.8 adds optional phrase markings for linked vocal replies, a read-only vocal balance check and offline lyrics verification steps. Existing v1.4 session files remain compatible.

2026-12-16 · v1.7 adds five synth and arrangement strategies, a two-bar stem generator, a vocal pickup calculator and separate comparison checks for the techniques in use. Existing v1.4 session files remain compatible.

2026-12-16 · v1.6 adds second-pass vocal changes, alternate replies, staggered entrances and opening callbacks. The planner compares landmarks across passes. Review and delivery track what survived the edit.

2026-12-16 · v1.5 adds separate vocal and accompaniment cues, call and response, returning hooks, a worked phrase map and audio comparison checks.

2026-12-15 · v1.4 workflow update adds [two- and three-track examples](.agents/skills/edm-dj-producer/references/remix.md), checks for changes in the backing track, vocal handoffs and room sound, an optional minimum duration, and local references to approved releases.

2026-12-14 · v1.4 adds beat comparisons, separate checks for feedback inside a section, section length reviews and verification of the audio delivered to the listener. Existing v1.2 and v1.3 sessions retain their original checks.

2026-12-14 · v1.3 adds seven arrangement strategies, matched excerpts from different start times, section reviews and master timestamp checks.

2026-12-14 · v1.2 adds source phrase auditions, full-mix checks for recurring issues, before-and-after review and master verification.

2026-12-14 · v1.1 adds staged production checks, locked blind comparisons and evidence tracking.

2026-12-14 · v1.0 adds project startup instructions, twelve transition strategies, a cue planner, a blind listening bench and a local append-only feedback log.
