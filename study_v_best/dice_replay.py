"""Real-dice replay: re-deal the exact dice of real games, keep who started, and play each policy against the opponent's
fitted model (test table, else pool). 10 plays per game per policy. Gives expected W-L on the real hands."""
import json, random, collections
from multiprocessing import Pool
from ldcore import play
from run import build, Bound
from models import TABLES
G = json.load(open('data/games.json'))
RB = json.load(open('data/rules3_best.json'))
POL = {'current Pirate29251(+guard loop)': ('pirate29251',), 'FT 33219': ('ft',), 'STRICT 33253': ('strict',),
       'BEST-prompt': ('rules3', dict(RB, safe_ids=[5862, 1644, 5794])), 'BEST-code': ('bayes2', {'gamma': 0.45, 'per_opp': True, 'table': 'train'})}
def one(x):
    pn, g = x; rng = random.Random(g['id']); H = build(POL[pn])
    o = str(g['opp']); O = build(('model', o if o in TABLES['test'] and TABLES['test'][o]['n'] >= 20 else 'pool', 'test'))
    start = 0 if g['H'] and g['H'][0]['a'] == g['me'] else 1
    w = 0
    for _ in range(10):
        r, _, _ = play(Bound(H, g['opp'], rng), Bound(O, g['me'], rng), rng, start=start, dice=[g['my'], g['od']])
        w += (r == 0)
    return pn, g['id'], w / 10
if __name__ == '__main__':
    tonight = [g for g in G if 'hand(Pirate' in g['ver'] and g['ts'] >= '2026-11-30' and g['my'] and g['od']]
    recent = [g for g in G if g['me'] in (586, 5823) and g['my'] and g['od'] and g['id'] >= 255178 and 'hand' not in g['ver']][-300:]
    out = {}
    with Pool(6) as p:
        for label, S in (('tonight hand-loop', tonight), ('recent 300 real games', recent)):
            res = p.map(one, [(pn, g) for pn in POL for g in S])
            act = sum(g['win'] for g in S)
            out[label] = {'n': len(S), 'actual_W': act}
            print(f'{label}: n={len(S)} actual {act}-{len(S)-act}')
            for pn in POL:
                e = sum(v for a, _, v in res if a == pn); out[label][pn] = e
                print(f'   {pn:32s} expected {e:.1f}-{len(S)-e:.1f}')
    json.dump(out, open('data/dice_replay.json', 'w'), indent=1)
