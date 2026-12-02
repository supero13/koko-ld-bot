import json, sys
from multiprocessing import Pool
from run import match
SET = json.load(open('/workspace/haloarena-strategy/study_v_best/data/oppset.json')) + [[5944, 8], [5996, 8]]
def suite(hs, n=1000, pool=None, seed=7, hid=586, opps=SET):
    res = {}; tw = tn = 0
    for o, wt in opps:
        W, N = match(hs, ('model', str(o)), oid=o, hid=hid, n=n, seed=seed + o, pool=pool)
        res[o] = (W, N); tw += W / N * wt; tn += wt
    return tw / tn, res
