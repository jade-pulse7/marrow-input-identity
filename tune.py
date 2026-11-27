import sys, glob, os
sys.path.insert(0, '/opt/data/work/marrow')
from model import load, features, dist, profile

def G():
    g = {}
    for f in sorted(glob.glob('/opt/data/work/marrow/recordings/*.jsonl')):
        stem = os.path.splitext(os.path.basename(f))[0]
        name, _ = stem.rsplit('-', 1)
        g.setdefault(name, []).append(features(load(f)))
    return g

g = G()
MOD = {'standard': ['speed_mean','speed_sd','still_frac','click_rate','click_gap_med','char_iv_med','char_iv_sd','corr_rate'],
       'assistive': ['speed_mean','speed_sd','still_frac','click_rate','click_gap_med','dict_burst_mean','dict_gap_med']}

for T in (1.2, 1.3, 1.4, 1.5, 1.6, 1.8):
    print("=== T =", T)
    for style in ('standard','assistive'):
        owner = f'owner-{style}'
        prof = profile(g[owner])
        gen = [dist(x, prof) for x in g[owner]] + [dist(x, prof) for x in g[f'owner-tired-{style}']]
        imp = [dist(x, prof) for x in g[f'stranger-{style}']] + [dist(x, prof) for x in g[f'mimic-{style}']]
        frr = sum(d > T for d in gen)/len(gen)
        far = sum(d <= T for d in imp)/len(imp)
        # swap: profile trained on stranger/mimic must reject owner genuine sessions
        swap_ok = True
        for who in (f'stranger-{style}', f'mimic-{style}'):
            sp = profile(g[who])
            opened = sum(dist(x, sp) <= T for x in g[owner])
            if opened: swap_ok = False
        print(f"  {style:9s} FRR={frr:5.1%} FAR={far:5.1%} swap={'PASS' if swap_ok else 'FAIL'}")
