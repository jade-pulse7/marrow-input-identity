"""Train and test the Marrow identity model, offline, on marrow.recording.v1.

One enrolled user per input style (owner-standard, owner-assistive). The model
fits on the owner's TRAIN sessions only. The accept threshold T=THRESHOLD is a
design constant fixed before any test session is scored (see model.py, README).

Per style it prints:
  - false-reject rate (doubts the real user, including the tired owner),
  - false-accept rate (lets a stranger or a mimic in),
  - swap test: a profile trained on someone else must not open for the owner.

Usage:  python3 train_test.py [recordings_dir]
"""
import glob, os, sys
from model import (FEATURES, STYLE_FEATURES, THRESHOLD, load, features,
                   dist, profile)


def people(rec_dir):
    g = {}
    for f in sorted(glob.glob(os.path.join(rec_dir, "*.jsonl"))):
        stem = os.path.splitext(os.path.basename(f))[0]
        name, idx = stem.rsplit("-", 1)
        g.setdefault(name, []).append((int(idx), f))
    return g


def split(group):
    group = sorted(group)
    feats = [(i, features(load(f))) for i, f in group]
    h = max(1, len(feats) // 2)
    return feats[:h], feats[h:]


def report(rec_dir):
    g = people(rec_dir)
    summary = {}
    for style in ("standard", "assistive"):
        feats = STYLE_FEATURES[style]
        owner = f"owner-{style}"
        if owner not in g:
            continue
        tr, te = split(g[owner])
        prof = profile([x for _, x in tr])
        dist_of = lambda x: dist(x, prof, feats)

        genuine = [(i, dist_of(x)) for i, x in te]
        tired = f"owner-tired-{style}"
        if tired in g:
            _, tte = split(g[tired])
            genuine += [(i, dist_of(x)) for i, x in tte]
        impostor = []
        for who in (f"stranger-{style}", f"mimic-{style}"):
            if who in g:
                _, ite = split(g[who])
                impostor += [(i, dist_of(x)) for i, x in ite]

        frr = sum(d > THRESHOLD for _, d in genuine) / len(genuine)
        far = sum(d <= THRESHOLD for _, d in impostor) / len(impostor)

        swap_ok, detail = True, []
        for who in (f"stranger-{style}", f"mimic-{style}"):
            if who not in g:
                continue
            other = profile([x for _, x in split(g[who])[0]])
            opened = sum(dist(x, other, feats) <= THRESHOLD for _, x in te)
            if opened:
                swap_ok = False
                detail.append(f"{who}:{opened}/{len(te)}")

        print(f"\n=== {style} ===")
        print(f"  threshold T={THRESHOLD} (fixed before test); "
              f"train_n={len(tr)} test_n={len(te)}")
        print(f"  false-reject (tired owner doubted): {frr:.1%}")
        print(f"  false-accept (stranger/mimic in):   {far:.1%}")
        print(f"  swap test (other profile opens owner): "
              f"{'PASS' if swap_ok else 'FAIL ' + ', '.join(detail)}")
        summary[style] = dict(frr=frr, far=far, swap=swap_ok)
    return summary


if __name__ == "__main__":
    rec = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "recordings")
    report(rec)
