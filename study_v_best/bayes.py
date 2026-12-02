"""BEST-code: Bayesian best response. Posterior over the opponent's 7776 possible hands from its bids (fitted profile),
then pick the action with the highest win chance: challenge = P(their bid false); bid = sum_h w_h [P(call|h)*true(h) + (1-P(call|h))*gamma]."""
import numpy as np
from ldcore import cnt, RANK, TOTAL, min_q, best_face, CNT, HANDS
from models import Model, posterior
U = np.ones(len(HANDS)) / len(HANDS)
class Bayes:
    def __init__(s, gamma=0.45, model_id='pool', per_opp=True, maxjump=3, ones=False, name=None, table=None):
        s.table = table; s.g = gamma; s.default = Model(model_id, table=table); s.per_opp = per_opp; s.maxjump = maxjump; s.ones = ones
        s.cache = {}; s.name = name or f'Bayes(g={gamma},{"opp" if per_opp else "pool"})'
    def model(s, opp):
        if not s.per_opp or opp is None: return s.default
        if opp not in s.cache:
            from models import M, TABLES
            T = TABLES[s.table] if s.table else M
            s.cache[opp] = Model(opp, table=s.table) if str(opp) in T and T[str(opp)]['n'] >= 20 else s.default
        return s.cache[opp]
    def evaluate(s, d, hist, me, opp=None):
        m = s.model(opp)
        last = (hist[-1][1], hist[-1][2]) if hist else None
        w = posterior(m, hist, me) if hist else U
        mine = {f: cnt(d, f) for f in range(1, 7)}
        out = []
        if last:
            q, f = last
            ptrue = float(w[(mine[f] + CNT[:, f]) >= q].sum())
            out.append((1 - ptrue, ('c',), ptrue))
        faces = [2, 3, 4, 5, 6] + ([1] if s.ones else [])
        for f in faces:
            q0 = min_q(f, last)
            for q in range(q0, min(TOTAL, q0 + s.maxjump) + 1):
                k = q - CNT[:, f]
                pc = m.pc_arr[np.clip(k + 10, 0, 20)]
                tr = (mine[f] + CNT[:, f]) >= q
                ev = float((w * (pc * tr + (1 - pc) * s.g)).sum())
                out.append((ev, ('b', q, f), float(w[tr].sum())))
        out.sort(key=lambda x: (-x[0], x[1][0] == 'c'))
        return out
    def act(s, d, hist, me, opp=None, rng=None):
        if (not hist) and getattr(s, 'open_style', 'bayes') == 'varied':
            from open_bid import open_action
            return open_action(d, rng)
        return s.evaluate(d, hist, me, opp)[0][1]

class Bayes2(Bayes):
    """Two-ply: for each of our bids, model the opponent's call/raise per hand, then our best reply to each raise
    (challenge vs a further bid valued with leaf gamma)."""
    def __init__(s, gamma=0.45, depth_jump=2, open_style='bayes', **kw):
        super().__init__(gamma=gamma, **kw); s.dj = depth_jump; s.open_style = open_style
        if 'name' not in kw: s.name = f'Bayes2(g={gamma},open={open_style})'
        s._pc = {}
    def PC(s, m, q, f):
        key = (id(m), q, f)
        v = s._pc.get(key)
        if v is None:
            v = m.pc_arr[np.clip(q - CNT[:, f] + 10, 0, 20)]; s._pc[key] = v
        return v
    def leaf(s, m, wr, mine, r):
        """unnormalized value of best reply at standing bid r with weights wr"""
        q, f = r
        best = float(wr[(mine[f] + CNT[:, f]) < q].sum())  # challenge
        for f2 in (2, 3, 4, 5, 6):
            q2 = min_q(f2, r)
            for qq in range(q2, min(TOTAL, q2 + 1) + 1):
                pc = s.PC(m, qq, f2); tr = (mine[f2] + CNT[:, f2]) >= qq
                v = float((wr * (pc * tr + (1 - pc) * s.g)).sum())
                if v > best: best = v
        return best
    def evaluate(s, d, hist, me, opp=None):
        from models import BF, BFC
        m = s.model(opp)
        last = (hist[-1][1], hist[-1][2]) if hist else None
        w = posterior(m, hist, me) if hist else U
        mine = {f: cnt(d, f) for f in range(1, 7)}
        out = []
        if last:
            q, f = last
            ptrue = float(w[(mine[f] + CNT[:, f]) >= q].sum()); out.append((1 - ptrue, ('c',), ptrue))
        pj = [m.jump.get(j, 0) for j in range(4)]
        for f in (2, 3, 4, 5, 6):
            q0 = min_q(f, last)
            for q in range(q0, min(TOTAL, q0 + s.dj) + 1):
                b = (q, f)
                pc = s.PC(m, q, f); tr = (mine[f] + CNT[:, f]) >= q
                ev = float((w * pc * tr).sum())
                wr0 = w * (1 - pc)
                if q >= TOTAL: ev += float(wr0[tr].sum()); out.append((ev, ('b', q, f), float(w[tr].sum()))); continue
                # opponent face choice
                nf = min_q(f, b) - CNT[:, f]
                mq_bf = np.array([0] + [b[0] if RANK[x] > RANK[f] else b[0] + 1 for x in range(1, 7)])[BF]
                dl = np.clip(nf - (mq_bf - BFC), -2, 2)
                pfol = np.array([m.fol[x] for x in range(-2, 3)])[dl + 2]
                pfol = np.where(BF == f, 1.0, pfol)
                for F2 in (2, 3, 4, 5, 6):
                    pface = pfol if F2 == f else np.where(BF == F2, 1 - pfol, 0.0)
                    if not pface.any(): continue
                    mq = min_q(F2, b)
                    for j in range(4):
                        if pj[j] <= 0: continue
                        qr = mq + j
                        if qr > TOTAL: qr = mq
                        wr = wr0 * pface * pj[j]
                        if mq > TOTAL:  # they must call
                            ev += float(wr[tr].sum()); continue
                        ev += s.leaf(m, wr, mine, (qr, F2))
                out.append((ev, ('b', q, f), float(w[tr].sum())))
        out.sort(key=lambda x: (-x[0], x[1][0] == 'c'))
        return out
