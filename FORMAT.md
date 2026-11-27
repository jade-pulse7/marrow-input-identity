# Marrow recording format v1 (`marrow.recording.v1`)

A recording is one JSON Lines file, one event per line, UTF-8. It describes a
single stretch of ordinary computer use by one person. Nothing here depends on
the capture machine: browser, macOS, Windows, or synthetic.

## Fields every event has

- `event` (string): `pointer`, `click`, or `text`.
- `t` (integer): milliseconds since the start of the recording. Monotonic.

## `pointer` event

- `x`, `y` (float in `[0,1]`): pointer position as a fraction of the screen.
  Never pixels, so a recording made on any screen size reads the same.

## `click` event

- `x`, `y` (float in `[0,1]`): position of the click.
- `button` (string, optional): `left` (default), `right`, `middle`.

## `text` event

- `text` (string): the characters that arrived together in this event.
- `source` (string): how they arrived. One of:
  - `typed` — a physical keyboard. Each event is normally one character.
  - `osk` — an on-screen keyboard (one character per event, slower).
  - `dictation` — inserted by software such as dictation. A whole word or
    phrase arrives in one event.

## Example (`recordings/example-typed.jsonl`)

```
{"event":"pointer","t":0,"x":0.50,"y":0.30}
{"event":"pointer","t":16,"x":0.52,"y":0.31}
{"event":"click","t":640,"x":0.52,"y":0.31,"button":"left"}
{"event":"text","t":900,"text":"h","source":"typed"}
{"event":"text","t":1010,"text":"i","source":"typed"}
{"event":"text","t":2600,"text":"hello","source":"dictation"}
```

## How the model uses it

The trainer turns one recording into a feature vector:

- pointer speed (fraction of screen per second) and its spread,
- the fraction of near-still samples (a slow or dwell-based pointer),
- click rate per minute and the median gap between clicks,
- for `typed`/`osk` text: median and spread of per-character intervals,
  and the correction rate (backspace / delete among text events),
- for `dictation` text: mean burst length (characters per event) and the
  median gap between bursts.

None of these read the content of what was typed; only timing, movement and
how the text arrived. That is why the format is safe to share.
