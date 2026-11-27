"""Generate fake Marrow recordings (marrow.recording.v1).

Two input styles, each with four people:
  style A "standard": mouse + physical keyboard (typed)
  style B "assistive": slow pointer + dictation-inserted text
People per style: owner, owner_tired, stranger, mimic.

Pure stdlib. Deterministic seeds so a fresh copy reproduces byte-for-byte.
"""
import json, os, random


def emit(path, events):
    with open(path, "w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, separators=(",", ":")))
            f.write("\n")


def pointer_track(rng, t0, n, start, speed, jitter, still_prob):
    """Return (events, end_t) for a pointer move of n samples."""
    ev, x, y, t = [], start[0], start[1], t0
    for _ in range(n):
        dt = int(rng.gauss(16, 4))
        dt = max(4, dt)
        t += dt
        if rng.random() < still_prob:
            jitter_now = jitter * 0.15
        else:
            jitter_now = jitter
        x = min(1.0, max(0.0, x + rng.gauss(0, speed) + rng.gauss(0, jitter_now)))
        y = min(1.0, max(0.0, y + rng.gauss(0, speed) + rng.gauss(0, jitter_now)))
        ev.append({"event": "pointer", "t": t, "x": round(x, 4), "y": round(y, 4)})
    return ev, t


def clicks(rng, t0, count, pos, gap_mu, gap_sd):
    ev, t = [], t0
    for _ in range(count):
        t += int(max(200, rng.gauss(gap_mu, gap_sd)))
        ev.append({"event": "click", "t": t, "x": rounds(rng, pos[0]),
                   "y": rounds(rng, pos[1]), "button": "left"})
    return ev, t


def rounds(rng, v):
    return round(min(1.0, max(0.0, v + rng.gauss(0, 0.02))), 4)


def typed_text(rng, t0, nchars, imu, isd, corr):
    """Per-character typed events. corr = backspace rate."""
    ev, t = [], t0
    words = "the quick brown fox jumps over lazy dog data check".split()
    for i in range(nchars):
        t += int(max(20, rng.gauss(imu, isd)))
        if rng.random() < corr:
            ev.append({"event": "text", "t": t, "text": "\b", "source": "typed"})
        else:
            ev.append({"event": "text", "t": t,
                       "text": rng.choice(words)[:1], "source": "typed"})
    return ev, t


def dict_bursts(rng, t0, nbursts, bmu, bsd, gmu, gsd):
    """Dictation: whole words arrive per event."""
    ev, t = [], t0
    words = ["schedule", "meeting", "tomorrow", "please", "review",
             "document", "quickly", "without", "camera", "audio"]
    for _ in range(nbursts):
        t += int(max(400, rng.gauss(gmu, gsd)))
        w = rng.choice(words)
        if rng.random() < 0.2:
            w = w + " " + rng.choice(words)
        ev.append({"event": "text", "t": t, "text": w, "source": "dictation"})
    return ev, t


def session_standard(rng, imu, isd, speed, corr, nptr=120, nclick=6):
    t = 0
    p, t = pointer_track(rng, t, nptr, (0.3, 0.4), speed, 0.004, 0.05)
    c, t = clicks(rng, t, nclick, (0.6, 0.5), 1400, 300)
    x, t = typed_text(rng, t, 160, imu, isd, corr)
    return p + c + x


def session_assistive(rng, bmu, gmu, speed, nptr=90, nburst=28):
    t = 0
    p, t = pointer_track(rng, t, nptr, (0.4, 0.5), speed, 0.002, 0.35)
    c, t = clicks(rng, t, 4, (0.5, 0.5), 2600, 500)
    d, t = dict_bursts(rng, t, nburst, bmu, 0.0, gmu, 220)
    return p + c + d


def main():
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recordings")
    os.makedirs(base, exist_ok=True)
    # style A parameters: (typed interval mean, sd, pointer speed, correction rate)
    std_people = {
        "owner-standard":        (95, 18, 0.006, 0.06),
        "owner-tired-standard":  (112, 24, 0.0052, 0.085),
        "stranger-standard":     (140, 30, 0.010, 0.03),
        "mimic-standard":        (96, 55, 0.006, 0.015),
    }
    # style B parameters: (burst mean chars, dict gap mean, pointer speed)
    asst_people = {
        "owner-assistive":       (1.0, 1800, 0.0016),
        "owner-tired-assistive": (1.0, 2080, 0.00145),
        "stranger-assistive":    (1.0, 1200, 0.0030),
        "mimic-assistive":       (1.0, 1790, 0.0042),
    }
    for name, (imu, isd, speed, corr) in std_people.items():
        for s in range(10):
            rng = random.Random(f"A:{name}:{s}")
            emit(os.path.join(base, f"{name}-{s}.jsonl"),
                 session_standard(rng, imu, isd, speed, corr))
    for name, (bmu, gmu, speed) in asst_people.items():
        for s in range(10):
            rng = random.Random(f"B:{name}:{s}")
            emit(os.path.join(base, f"{name}-{s}.jsonl"),
                 session_assistive(rng, bmu, gmu, speed))
    n = len(os.listdir(base))
    print(f"wrote {n} recordings to {base}")


if __name__ == "__main__":
    main()
