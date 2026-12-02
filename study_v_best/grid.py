import json, itertools, sys
from multiprocessing import Pool
from run import match
from models import TABLES
W8 = dict(json.load(open('data/oppset.json')))
TR = [(int(o), W8.get(int(o), 8)) for o, v in TABLES['train'].items() if o != 'pool' and v['n'] >= 30 and int(o) not in (586, 578, 5823)]
TR = sorted(TR, key=lambda t: -t[1])[:16]
def score(kw, table='train', opps=TR, n=1500, pool=None):
    tw = tn = 0
    for o, w in opps:
        W, N = match(('rules2', kw), ('model', str(o), table), oid=o, n=n, seed=5 + o, pool=pool, chunks=6)
        tw += W / N * w; tn += w
    return tw / tn
if __name__ == '__main__':
    p = Pool(6); res = []
    G = dict(open4=[0, 1], ko4=[-9, 1], c3=[2, 3, 9], c3nF=[1, 2, 9], c2=[3, 4], fb=[0, 1], tieF=[True, False], fjump_open=[0, 1], vjump=[False, True], open2=['exact', 'bluff'])
    keys = list(G)
    base = dict(open4=1, ko4=1, c3=3, c3nF=2, c2=4, fb=1, tieF=True, fjump_open=1, vjump=False, open2='exact')
    # coordinate ascent
    best = dict(base); bs = score(best, pool=p); print('base', round(100 * bs, 2), flush=True)
    for rnd in range(2):
        for k in keys:
            for v in G[k]:
                if v == best[k]: continue
                t = dict(best); t[k] = v; sc = score(t, pool=p)
                if sc > bs + 0.002: best, bs = t, sc; print('  improve', k, v, round(100 * bs, 2), flush=True)
    print('BEST', json.dumps(best), round(100 * bs, 2))
    json.dump(best, open('data/rules2_best.json', 'w'))
