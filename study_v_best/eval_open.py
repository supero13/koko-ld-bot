#!/usr/bin/env python3
"""Old BEST-code vs BEST-code with varied openings. Same holdout / h2h / dice-replay setup as the study."""
import json, time, sys
from multiprocessing import Pool
from run import match, build
from holdout import OPPS
from models import TABLES
from dice_replay import one
import dice_replay

OLD = ('bayes2', {'gamma': 0.45, 'per_opp': True, 'table': 'train', 'open_style': 'bayes'})
NEW = ('bayes2', {'gamma': 0.45, 'per_opp': True, 'table': 'train', 'open_style': 'varied'})
OLD_P = ('bayes2', {'gamma': 0.45, 'per_opp': False, 'open_style': 'bayes'})
NEW_P = ('bayes2', {'gamma': 0.45, 'per_opp': False, 'open_style': 'varied'})

def weighted_wl(per):
    tw = tn = 0
    for o, w in OPPS:
        W, N = per[o]
        tw += (W / N) * w; tn += w
    rate = tw / tn
    W1000 = int(round(rate * 1000)); return W1000, 1000 - W1000, rate

def holdout(p, spec, n=480):
    per = {}
    t = time.time()
    for o, w in OPPS:
        W, N = match(spec, ('model', str(o), 'test'), oid=o, n=n, seed=101 + o, pool=p, chunks=6)
        per[o] = [W, N]
        print(f'  opp {o} {W}-{N-W} ({N})', flush=True)
    wl = weighted_wl(per)
    print(f'  weighted per 1000: {wl[0]}-{wl[1]} ({100*wl[2]:.1f}%) in {time.time()-t:.0f}s', flush=True)
    return per, wl

if __name__ == '__main__':
    out = {}; t0 = time.time()
    p = Pool(6)
    print('HOLDOUT old', flush=True)
    po, wlo = holdout(p, OLD); out['holdout_old'] = {'per': po, 'wl1000': list(wlo[:2]), 'rate': wlo[2]}
    print('HOLDOUT new', flush=True)
    pn, wln = holdout(p, NEW); out['holdout_new'] = {'per': pn, 'wl1000': list(wln[:2]), 'rate': wln[2]}
    print('H2H', flush=True)
    for name, rival in (('Pirate29251', ('pirate29251',)), ('STRICT33253', ('strict',))):
        for label, spec in (('old', OLD_P), ('new', NEW_P)):
            W, N = match(spec, rival, oid=None, hid=None, n=1200, seed=7, pool=p, chunks=6)
            key = f'h2h_{label}_vs_{name}'
            out[key] = [W, N]
            print(f'  {label} vs {name}: {W}-{N-W} of {N} ({100*W/N:.1f}%)', flush=True)
    # dice replay
    print('REPLAY', flush=True)
    G = json.load(open('data/games.json'))
    tonight = [g for g in G if 'hand(Pirate' in g['ver'] and g['ts'] >= '2026-11-30' and g['my'] and g['od']]
    recent = [g for g in G if g['me'] in (586, 5823) and g['my'] and g['od'] and g['id'] >= 255178 and 'hand' not in g['ver']][-300:]
    POL = {'old': OLD, 'new': NEW}
    # monkeypatch dice_replay.POL / one uses POL[pn] and build
    dice_replay.POL = POL
    for label, S in (('tonight hand-loop', tonight), ('recent 257 real games', recent)):
        res = p.map(dice_replay.one, [(pn, g) for pn in POL for g in S])
        act = sum(g['win'] for g in S)
        rec = {'n': len(S), 'actual_W': act}
        print(f'{label}: n={len(S)} actual {act}-{len(S)-act}', flush=True)
        for pn in POL:
            e = sum(v for a, _, v in res if a == pn); rec[pn] = e
            print(f'   {pn:8s} expected {e:.1f}-{len(S)-e:.1f}', flush=True)
        out[label] = rec
    json.dump(out, open('data/eval_open.json', 'w'), indent=1)
    print('DONE in', int(time.time()-t0), 's', flush=True)
