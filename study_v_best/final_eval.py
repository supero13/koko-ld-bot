import json, sys, time
from multiprocessing import Pool
from run import match
from models import TABLES
from holdout import OPPS
RB = json.load(open('data/rules3_best.json'))
CONS = dict(RB, open2='exact', k2fol_m=1, k3fol_m=1)
CUR = {'FT/ZUGBO 33219': ('ft',), 'Pirate 31069': ('pirate31069',), 'Pirate 29251': ('pirate29251',), 'Koko IRONCLAD_V6 33343': ('kokov6',),
       'Koko STRICT 33253': ('strict',), 'Supero v14': ('v14',)}
NEW = {'BEST-prompt': ('rules3', RB), 'BEST-prompt-safe': ('rules3', CONS)}
CODE = {'BEST-code': ('bayes2', {'gamma': 0.45, 'per_opp': True, 'table': 'train'})}
CODE_POOL = ('bayes2', {'gamma': 0.45, 'per_opp': False})
if __name__ == '__main__':
    p = Pool(6); R = {'holdout': {}, 'h2h': {}, 'opps': OPPS}; t = time.time()
    for name, hs in list(CUR.items()) + list(NEW.items()) + list(CODE.items()):
        n = 480 if hs[0] == 'bayes2' else 4800
        per = {}
        for o, w in OPPS:
            W, N = match(hs, ('model', str(o), 'test'), oid=o, n=n, seed=101 + o, pool=p, chunks=6); per[o] = [W, N]
        R['holdout'][name] = per; print('holdout', name, round(time.time() - t), flush=True)
        json.dump(R, open('data/final_eval.json', 'w'))
    for cn, chs in CUR.items():
        for nn, nhs in list(NEW.items()) + [('BEST-code', CODE_POOL)]:
            n = 1200 if nhs[0] == 'bayes2' else 12000
            W, N = match(nhs, chs, oid=None, hid=None, n=n, seed=7, pool=p, chunks=6)
            R['h2h'][f'{nn} vs {cn}'] = [W, N]; print('h2h', nn, cn, W, N, flush=True)
            json.dump(R, open('data/final_eval.json', 'w'))
    W, N = match(CODE_POOL, ('rules3', RB), oid=None, hid=None, n=1200, seed=9, pool=p, chunks=6); R['h2h']['BEST-code vs BEST-prompt'] = [W, N]
    W, N = match(('rules3', RB), ('rules3', RB), oid=None, hid=None, n=12000, seed=9, pool=p, chunks=6); R['h2h']['BEST-prompt mirror'] = [W, N]
    json.dump(R, open('data/final_eval.json', 'w')); print('DONE', flush=True)
