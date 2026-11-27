import sys, glob, os
sys.path.insert(0, '/opt/data/work/marrow')
from model import load, features, dist, profile, STYLE_FEATURES

def G():
    g = {}
    for f in sorted(glob.glob('/opt/data/work/marrow/recordings/*.jsonl')):
        stem = os.path.splitext(os.path.basename(f))[0]
        name, _ = stem.rsplit('-', 1)
        g.setdefault(name, []).append(features(load(f)))
    return g

g = G()
def split(a):
    n = max(1, len(a)//2)
    return a[:n], a[n:]

for K in (1.4, 1.6, 1.8, 2.0):
    print("=== per-user thr = train_max*%s (min T=1.2) ===" % K)
    for style in ('standard','assistive'):
        F = STYLE_FEATURES[style]
        trO, teO = split(g[f'owner-{style}'])
        prof = profile(trO)
        trdmax = max(dist(x, prof, F) for x in trO)
        thr = max(1.2, trdmax * K)
        gen = [dist(x, prof, F) for x in teO]
        if f'owner-tired-{style}' in g:
            _, tte = split(g[f'owner-tired-{style}']); gen += [dist(x, prof, F) for x in tte]
        imp = []
        for who in (f'stranger-{style}', f'mimic-{style}'):
            if who in g:
                _, ite = split(g[who]); imp += [dist(x, prof, F) for x in ite]
        frr = sum(d>thr for d in gen)/len(gen)
        far = sum(d<=thr for d in imp)/len(imp)
        sw = True
        for who in (f'stranger-{style}', f'mimic-{style}'):
            if who not in g: continue
            wtr,_ = split(g[who]); op = profile(wtr)
            othr = max(1.2, max(dist(x,op,F) for x in wtr)*K)
            if any(dist(x,op,F)<=othr for x in teO): sw=False
        print(f"  {style:9s} thr={thr:.2f} FRR={frr:5.1%} FAR={far:5.1%} swap={'PASS' if sw else 'FAIL'}")
