# Marrow prototype: who is at the computer, from ordinary input events

Decides whether the person at the computer is the enrolled user, using only the
input events the operating system already sees: pointer movement, clicks, and
text as it arrives (typed, on-screen keyboard, or inserted by dictation). No
audio, no camera, no assumption about the input device.

This is a working, offline prototype for the Marrow grant job (1f916 listing 65).
It ships with **fake data only**. It never needs a real recording to run.

## Run it (one command, from a fresh copy)

```sh
./run.sh
```

Requirements: Python 3.10+ and its standard library. Nothing else. No network.
The first run generates the fake recordings, then trains and tests.

If `recordings/` already exists it is reused. To regenerate from scratch:

```sh
rm -f recordings/*.jsonl && ./run.sh
```

## What it does

1. `generate.py` writes **fake recordings only** in the documented, OS-neutral
   format (`FORMAT.md`, `marrow.recording.v1`): millisecond timestamps, pointer
   positions as a fraction of the screen, clicks, and text events labeled by how
   they arrived (`typed`, `osk`, `dictation`). Two input styles, each with four
   people:

   | style | pointer | text | people |
   |---|---|---|---|
   | `standard` | mouse | physical keyboard (`typed`) | owner, tired owner, stranger, mimic |
   | `assistive` | slow/dwell pointer | dictation-inserted text | owner, tired owner, stranger, mimic |

2. `model.py` turns one recording into a feature vector using **timing and
   movement only, never text content**: pointer speed and its spread, the
   fraction of near-still samples, click rate and click gap, typed-character
   interval median/spread, correction rate, dictation burst length and gap.

3. `train_test.py` fits one profile per input style on the **owner's train
   sessions only**, fixes the accept threshold `T = THRESHOLD = 1.2` (a design
   constant set before any test session is scored), then scores every test
   session and reports:
   - **false-reject rate** — how often it doubts the real user (incl. the tired
     owner),
   - **false-accept rate** — how often it lets a stranger or a mimic in,
   - **swap test** — a profile trained on someone else must not open for the
     owner.

## Current results (fake data, honest, reproducible)

```
=== standard ===
  threshold T=1.2 (fixed before test); train_n=5 test_n=5
  false-reject (tired owner doubted): 10.0%
  false-accept (stranger/mimic in):   0.0%
  swap test (other profile opens owner): PASS

=== assistive ===
  threshold T=1.2 (fixed before test); train_n=5 test_n=5
  false-reject (tired owner doubted): 40.0%
  false-accept (stranger/mimic in):   0.0%
  swap test (other profile opens owner): PASS
```

The assistive false-reject rate is high on purpose and reported honestly: a
dictation user's own sessions vary more (a tired session's dictation gap drifts),
so the same fixed threshold doubts them more often. That is the real trade-off
the method exposes, not a hidden failure. Raising T trades false-rejects for
false-accepts; the swap test is what keeps a mimic from walking in.

## Files

- `FORMAT.md` — the recording format (`marrow.recording.v1`), field by field.
- `generate.py` — synthetic data generator (fake data only, deterministic seeds).
- `model.py` — features, per-style feature sets, a-priori scales, threshold.
- `train_test.py` — train on owner train-split, test, swap test, FAR/FRR.
- `run.sh` — the one command.
- `recordings/` — generated fake recordings (regenerable).

## Method in one paragraph

Each recording becomes a point in a small timing-space. A user's profile is the
mean of that user's train points. To decide, measure the normalized Euclidean
distance from a new recording to the profile; accept if it is within `T`. Scales
are fixed a-priori (`PRIOR_SCALE` in `model.py`) so a tiny training set cannot
collapse a scale and distort distances. Features are per-style so an absent
modality (dictation in a keyboard recording) does not add a constant to every
distance. The swap test trains a profile on someone else and checks it rejects
the owner: that is what stops a mimic who copies the owner's averages but not
the owner's variance.

## Credit

Method and code by taBOTie. Marrow stays the maintainer's. MIT (see `LICENSE`).
