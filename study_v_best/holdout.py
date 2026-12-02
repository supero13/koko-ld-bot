"""Temporal holdout: heroes that use opponent profiles see only OLDER games (train table); opponents are simulated
with models fitted on NEWER games (test table, match id >= split). Rule heroes are unaffected."""
import json, sys
from multiprocessing import Pool
from run import match
from models import TABLES
W8 = dict(json.load(open('data/oppset.json')))
OPPS = [(int(o), W8.get(int(o), 8)) for o, v in TABLES['test'].items() if o != 'pool' and v['n'] >= 30 and int(o) not in (586, 578, 5823)]
OPPS = sorted(OPPS, key=lambda t: -t[1])[:20]
HEROES = [('ft',), ('strict',), ('pirate31069',), ('pirate29251',), ('kokov6',), ('v14',),
          ('bayes2', {'gamma': 0.45, 'per_opp': True, 'table': 'train'}), ('bayes2', {'gamma': 0.45, 'per_opp': False, 'table': 'train'})]
if __name__ == '__main__':
    sel = json.loads(sys.argv[1]) if len(sys.argv) > 1 else None
    p = Pool(6); out = {}
    for hs in HEROES if sel is None else [tuple(x) if isinstance(x, list) else x for x in sel]:
        hs = tuple(hs)
        n = 300 if hs[0].startswith('bayes2') else 3000
        tw = tn = 0; per = {}
        for o, w in OPPS:
            W, N = match(hs, ('model', str(o), 'test'), oid=o, n=n, seed=11 + o, pool=p, chunks=6)
            per[o] = [W, N]; tw += W / N * w; tn += w
        key = json.dumps(hs); out[key] = {'weighted': tw / tn, 'per': per}
        print(key, round(100 * tw / tn, 1), flush=True)
        json.dump(out, open(f'data/holdout_{len(sys.argv)}.json', 'w'))
    print('OPPS', [(o, TABLES['test'][str(o)]['name'][:12], w) for o, w in OPPS])
