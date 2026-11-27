"""Train and test a Marrow identity model, offline, on marrow.recording.v1.

Usage:
  python3 train_test.py [recordings_dir]

It builds one profile per enrolled user from that user's TRAIN sessions only,
fixes its acceptance threshold on TRAIN data only, then scores every TEST
session. It prints, per user:
  - swap test: a profile trained on someone else must not open for this user,
  - false-reject rate (doubts the real user, incl. the tired owner),
  - false-accept rate (lets a stranger or a mimic in).

Feature vector per recording (all timing/movement only, never text content):
  speed_mean, speed_sd, still_frac, click_rate, click_gap_med,
  char_iv_med, char_iv_sd, corr_rate, dict_burst_mean, dict_gap_med
"""
import glob, json, os, statistics as st, sys

FEATURES = ("speed_mean", "speed_sd", "still_frac", "click_rate",
            "click_gap_med", "char_iv_med", "char_iv_sd", "corr_rate",
            "dict_burst_mean", "dict_gap_med")

# Per-style feature sets: only the modalities a style actually uses, so a
# structurally-absent feature (e.g. dictation in a mouse+keyboard recording)
# does not add a constant to every distance.
STYLE_FEATURES = {
    "standard": ("speed_mean", "speed_sd", "still_frac", "click_rate",
                 "click_gap_med", "char_iv_med", "char_iv_sd", "corr_rate"),
    "assistive": ("speed_mean", "speed_sd", "still_frac", "click_rate",
                  "click_gap_med", "dict_burst_mean", "dict_gap_med"),
}

# Accept if the normalized distance is <= THRESHOLD. THIS IS A DESIGN CONSTANT,
# fixed before any test session is scored (documented in README and FORMAT.md).
THRESHOLD = 1.2


def load(path):
    ev = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                ev.append(json.loads(line))
    return ev


def features(ev):
    ptr = [e for e in ev if e["event"] == "pointer"]
    clk = [e for e in ev if e["event"] == "click"]
    txt = [e for e in ev if e["event"] == "text"]
    typed = [e for e in txt if e.get("source") in ("typed", "osk")]
    dictn = [e for e in txt if e.get("source") == "dictation"]

    # pointer speed = fraction-of-screen per second between samples
    speeds = []
    for a, b in zip(ptr, ptr[1:]):
        dt = (b["t"] - a["t"]) / 1000.0
        if dt <= 0:
            continue
        d = ((b["x"] - a["x"]) ** 2 + (b["y"] - a["y"]) ** 2) ** 0.5
        speeds.append(d / dt)
    speed_mean = st.mean(speeds) if speeds else 0.0
    speed_sd = st.pstdev(speeds) if len(speeds) > 1 else 0.0
    still_frac = (sum(1 for s in speeds if s < 0.02) / len(speeds)) if speeds else 0.0

    dur_min = (ev[-1]["t"] - ev[0]["t"]) / 60000.0 if ev else 1.0
    dur_min = dur_min or 1.0
    click_rate = len(clk) / dur_min
    gaps = [(b["t"] - a["t"]) for a, b in zip(clk, clk[1:])]
    click_gap_med = st.median(gaps) if gaps else 0.0

    ivs = [(b["t"] - a["t"]) for a, b in zip(typed, typed[1:])]
    char_iv_med = st.median(ivs) if ivs else 0.0
    char_iv_sd = st.pstdev(ivs) if len(ivs) > 1 else 0.0
    backs = sum(1 for e in typed if e.get("text") in ("\b", "\x08"))
    corr_rate = backs / len(typed) if typed else 0.0

    lens = [len(e.get("text", "")) for e in dictn]
    dict_burst_mean = st.mean(lens) if lens else 0.0
    dg = [(b["t"] - a["t"]) for a, b in zip(dictn, dictn[1:])]
    dict_gap_med = st.median(dg) if dg else 0.0

    return dict(zip(FEATURES, (speed_mean, speed_sd, still_frac, click_rate,
                               click_gap_med, char_iv_med, char_iv_sd,
                               corr_rate, dict_burst_mean, dict_gap_med)))


# A-priori feature scales, fixed before any test data is seen (documented in
# FORMAT.md). They set what "one unit of difference" means per feature, so a
# tiny training set cannot collapse a scale to near-zero and blow up distances.
PRIOR_SCALE = {
    "speed_mean": 0.20, "speed_sd": 0.15, "still_frac": 0.01,
    "click_rate": 5.0, "click_gap_med": 700.0, "char_iv_med": 45.0,
    "char_iv_sd": 14.0, "corr_rate": 0.06, "dict_burst_mean": 1.0,
    "dict_gap_med": 500.0,
}


def dist(a, b, feats=None):
    feats = feats or FEATURES
    return (sum(((a[f] - b[f]) / PRIOR_SCALE[f]) ** 2 for f in feats)) ** 0.5


def profile(feats):
    return {f: st.mean(x[f] for x in feats) for f in FEATURES}
