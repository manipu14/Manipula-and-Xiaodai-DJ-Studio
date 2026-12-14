# Manipula & XIAODAI · DJ Studio

A production skill for DJ edits and mashups. Prepare phrase cards, choose a transition, compare level-matched alternatives and revisit earlier listening notes. The agent instructions and listening interface are in Chinese.

## Quick start

From the project root with Python 3.10+ and FFmpeg including ffprobe on PATH, run

```sh
skill=.agents/skills/edm-dj-producer
dj="$skill/scripts/dj.py"
python3 -B "$dj" start
python3 -B "$dj" plan "$skill/references/example.json"
python3 -B "$skill/scripts/test_dj.py"
```

Edit a local copy of the [cue sheet](.agents/skills/edm-dj-producer/references/example.json). Times are seconds. Mark audible conditions using the first value of each [strategy](.agents/skills/edm-dj-producer/references/strategies.json). The planner uses your annotations and retrieves relevant past decisions. Confirm downbeats, key and hook placement by ear.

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

## Changelog

2026-12-14 · v1.4 adds beat comparisons, separate checks for feedback inside a section, section length reviews and verification of the audio delivered to the listener. Existing v1.2 and v1.3 sessions retain their original checks.

2026-12-14 · v1.3 adds seven arrangement strategies, matched excerpts from different start times, section reviews and master timestamp checks.

2026-12-14 · v1.2 adds source phrase auditions, full-mix checks for recurring issues, before-and-after review and master verification.

2026-12-14 · v1.1 adds staged production checks, locked blind comparisons and evidence tracking.

2026-12-14 · v1.0 adds project startup instructions, twelve transition strategies, a cue planner, a blind listening bench and a local append-only feedback log.
