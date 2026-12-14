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

## Make a blind test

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

2026-12-14 · v1.0 adds project startup instructions, twelve transition strategies, a cue planner, a blind listening bench and a local append-only feedback log.
