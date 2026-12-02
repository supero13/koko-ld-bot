import json, sys
from multiprocessing import Pool
from run import match
from grid import TR
def score(kw, table='train', opps=TR, n=2000, pool=None):
    tw = tn = 0
    for o, w in opps:
        W, N = match(('rules3', kw), ('model', str(o), table), oid=o, n=n, seed=5 + o, pool=pool, chunks=6)
        tw += W / N * w; tn += w
    return tw / tn
if __name__ == '__main__':
    p = Pool(6)
    G = dict(open4=[0, 1, 2], open2=['exact', 'bluff'], ko4=[-9, 0, 1, 2], k3nF=[1, 2, 3, 9], k3fol_m=[0, 1, 2, 9], k3kR=[0, 1, 2], jump_k=[-9, 0, 1, 2],
             jump_open_only=[False, True], k2fol_m=[0, 1, 2, 9], k2kR=[1, 2, 3, 4], s3=[False, True], s3kR=[0, 1, 2, 3], s3m=[3, 4], late_jump_k=[-9, -1, 0, 1], open_jump2_k=[-9, -1, 0, 1], k4q=[0, 4, 5, 6], k3q=[5, 6, 7, 99])
    best = json.load(open('data/rules3_best.json')) if len(sys.argv) > 1 else {}; bs = score(best, pool=p); print('base', round(100 * bs, 2), flush=True)
    for rnd in range(3):
        ch = False
        for k, vals in G.items():
            for v in vals:
                t = dict(best); t[k] = v
                if t == best: continue
                sc = score(t, pool=p)
                if sc > bs + 0.0015: best, bs, ch = t, sc, True; print('  improve', k, v, round(100 * bs, 2), flush=True)
        if not ch: break
    print('BEST', json.dumps(best), round(100 * bs, 2))
    json.dump(best, open('data/rules3_best.json', 'w'))
