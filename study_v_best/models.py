"""Opponent behaviour model fitted from revealed hands (data/oppmodels.json), usable both as a sim opponent
(sample actions) and as a likelihood (vectorized over all 7776 hands) for the Bayesian hero."""
import json, random, numpy as np
from ldcore import cnt, best_face, min_q, RANK, TOTAL, HANDS, CNT
M = json.load(open(__import__("os").path.dirname(__import__("os").path.abspath(__file__))+'/data/oppmodels.json'))
import os
TABLES = {}
for _t in ('train', 'test'):
    _p = __import__("os").path.dirname(__import__("os").path.abspath(__file__))+f'/data/oppmodels_{_t}.json'
    if os.path.exists(_p): TABLES[_t] = json.load(open(_p))
BF = np.array([best_face(list(h)) for h in HANDS], dtype=np.int8)
BFC = CNT[np.arange(len(HANDS)), BF]
def _sm(h, keys, prior, w):
    tot = sum(h.get(str(k), h.get(k, 0)) for k in keys)
    return {k: (h.get(str(k), h.get(k, 0)) + w * prior[k]) / (tot + w) for k in keys}
class Model:
    def __init__(s, aid, w=8.0, table=None):
        T = TABLES[table] if table else M
        s.aid = str(aid); P = T['pool']; X = T.get(s.aid, P); s.name = X.get('name', s.aid)
        ok = [-3, -2, -1, 0, 1, 2, 3]
        po = {k: (P['open'].get(str(k), 0) + .5) / (sum(P['open'].values()) + 3.5) for k in ok}
        s.open = _sm(X['open'], ok, po, w)
        fb = X['face'].get('best', 0); fo = X['face'].get('other', 0)
        s.p_best = (fb + w * .85) / (fb + fo + w)
        s.pc = {}
        for k in range(-2, 7):
            pr_c = P['called'].get(str(k), 0); pr_r = P['raised'].get(str(k), 0)
            prior = (pr_c + .5) / (pr_c + pr_r + 1)
            c = X['called'].get(str(k), 0); r = X['raised'].get(str(k), 0)
            s.pc[k] = min(.98, max(.01, (c + w * prior) / (c + r + w)))
        s.fol = {}
        for dl in range(-2, 3):
            a, t = P['fol'].get(str(dl), [0, 0]); prior = (a + .5) / (t + 1)
            a2, t2 = X['fol'].get(str(dl), [0, 0]); s.fol[dl] = min(.97, max(.03, (a2 + w * prior) / (t2 + w)))
        jk = [0, 1, 2, 3]; pj = {k: (P['jump'].get(str(k), 0) + .5) / (sum(P['jump'].values()) + 2) for k in jk}
        s.jump = _sm(X['jump'], jk, pj, w)
        s.pc_arr = np.array([s.pc[max(-2, min(k, 6))] for k in range(-10, 11)])  # index k+10
    def pcall(s, k): return s.pc[max(-2, min(int(k), 6))]
    # ---- sampling (sim opponent)
    def act(s, d, hist, me, opp=None, rng=random):
        last = (hist[-1][1], hist[-1][2]) if hist else None
        bf = best_face(d)
        if not last:
            ks = list(s.open); dd = rng.choices(ks, [s.open[k] for k in ks])[0]
            if rng.random() < s.p_best:
                m = cnt(d, bf); f = rng.choice([x for x in range(2, 7) if cnt(d, x) == m])
            else:
                o = [x for x in range(2, 7) if cnt(d, x) < cnt(d, bf)]; f = rng.choice(o) if o else bf
            return ('b', max(1, min(TOTAL, cnt(d, f) + dd)), f)
        q, f0 = last; k = q - cnt(d, f0)
        if q >= TOTAL or rng.random() < s.pcall(k): return ('c',)
        if f0 == 1 or bf == f0: f = bf if f0 != 1 else bf
        else:
            dl = max(-2, min(2, (min_q(f0, last) - cnt(d, f0)) - (min_q(bf, last) - cnt(d, bf))))
            f = f0 if rng.random() < s.fol[dl] else bf
        js = list(s.jump); j = rng.choices(js, [s.jump[x] for x in js])[0]
        qq = min_q(f, last) + j
        if qq > TOTAL: qq = min_q(f, last)
        if qq > TOTAL: return ('c',)
        return ('b', qq, f)
    # ---- likelihood over all hands
    def lik_open(s, q, f):
        need = q - CNT[:, f]
        pn = np.array([s.open.get(int(x), 1e-3) for x in range(-6, 11)])[np.clip(need + 6, 0, 16)]
        onbest = CNT[:, f] == BFC
        return pn * np.where(onbest, s.p_best / 1.0, (1 - s.p_best))
    def lik_raise(s, last, b):
        q0, f0 = last; q, f = b
        k = q0 - CNT[:, f0]
        notcall = 1 - s.pc_arr[np.clip(k + 10, 0, 20)]
        # face choice
        if f0 == 1:
            pf = (BF == f).astype(float)
        else:
            nf = min_q(f0, last) - CNT[:, f0]
            # min_q for best face per hand
            mq_bf = np.array([0] + [last[0] if RANK[x] > RANK[f0] else last[0] + 1 for x in range(1, 7)])[BF]
            nb = mq_bf - BFC
            dl = np.clip(nf - nb, -2, 2)
            pfol = np.array([s.fol[x] for x in range(-2, 3)])[dl + 2]
            same = BF == f0
            pf = np.where(same, (f == f0) * 1.0, np.where(f == f0, pfol, np.where(BF == f, 1 - pfol, 0.0)))
            pf = np.maximum(pf, 0.02)  # off-model faces keep small weight
        j = q - min_q(f, last)
        pj = s.jump.get(min(max(j, 0), 3), 0.01) if j >= 0 else 0.01
        return notcall * pf * pj
def posterior(model, hist, me):
    w = np.ones(len(HANDS))
    for i, (p, q, f) in enumerate(hist):
        if p == me: continue
        if i == 0: w *= model.lik_open(q, f)
        else: w *= model.lik_raise((hist[i - 1][1], hist[i - 1][2]), (q, f))
    s = w.sum()
    return w / s if s > 0 else np.ones(len(HANDS)) / len(HANDS)
