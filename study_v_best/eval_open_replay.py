#!/usr/bin/env python3
"""Replay-only: old vs new open_style on tonight 21 + recent 257. POL defined in-module for Pool workers."""
import json, random, time
from multiprocessing import Pool
from ldcore import play
from run import build, Bound
from models import TABLES

OLD = ('bayes2', {'gamma': 0.45, 'per_opp': True, 'table': 'train', 'open_style': 'bayes'})
NEW = ('bayes2', {'gamma': 0.45, 'per_opp': True, 'table': 'train', 'open_style': 'varied'})
POL = {'old': OLD, 'new': NEW}

def one(x):
    pn, g = x
    rng = random.Random(g['id'])
    H = build(POL[pn])
    o = str(g['opp'])
    O = build(('model', o if o in TABLES['test'] and TABLES['test'][o]['n'] >= 20 else 'pool', 'test'))
    start = 0 if g['H'] and g['H'][0]['a'] == g['me'] else 1
    w = 0
    for _ in range(10):
        r, _, _ = play(Bound(H, g['opp'], rng), Bound(O, g['me'], rng), rng, start=start, dice=[g['my'], g['od']])
        w += (r == 0)
    return pn, g['id'], w / 10

if __name__ == '__main__':
    G = json.load(open('data/games.json'))
    tonight = [g for g in G if 'hand(Pirate' in g['ver'] and g['ts'] >= '2026-11-30' and g['my'] and g['od']]
    recent = [g for g in G if g['me'] in (586, 5823) and g['my'] and g['od'] and g['id'] >= 255178 and 'hand' not in g['ver']][-300:]
    out = json.load(open('data/eval_open.json'))
    t0 = time.time()
    with Pool(6) as p:
        for label, S in (('tonight hand-loop', tonight), ('recent 257 real games', recent)):
            print(f'REPLAY {label} n={len(S)}', flush=True)
            res = p.map(one, [(pn, g) for pn in POL for g in S])
            act = sum(g['win'] for g in S)
            rec = {'n': len(S), 'actual_W': act}
            print(f'{label}: n={len(S)} actual {act}-{len(S)-act}', flush=True)
            for pn in POL:
                e = sum(v for a, _, v in res if a == pn)
                rec[pn] = e
                print(f'   {pn:8s} expected {e:.1f}-{len(S)-e:.1f}', flush=True)
            out[label] = rec
    json.dump(out, open('data/eval_open.json', 'w'), indent=1)
    print('DONE replay in', int(time.time()-t0), 's', flush=True)
