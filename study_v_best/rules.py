"""BEST-prompt rule family (what the site prompt says, encoded exactly). Parameters tuned in simulation."""
from ldcore import cnt, RANK, TOTAL, min_q, best_face
class Rules:
    def __init__(s, open_mode='mB', T4=4, k4kR=-9, k3kR=1, k2kR=2, open_k3=True, read_open=True, read_slack=1,
                 follow_m=1, follow_k=2, jump=False, s3=3, under=(1122, 5597, 586), name=None, counters=False):
        s.__dict__.update(locals()); del s.__dict__['s']; s.name = name or 'Rules'
    def act(s, d, hist, me, opp=None, rng=None):
        B = best_face(d); mB = cnt(d, B)
        last = (hist[-1][1], hist[-1][2]) if hist else None
        if not last:
            if s.open_mode == 'mB': return ('b', max(1, mB), B)
            if s.open_mode == 'mB-1': return ('b', max(1, mB - 1), B)
            L = min(x for x in range(2, 7) if cnt(d, x) == mB); return ('b', max(1, mB - 1), L)
        q, F = last; mF = cnt(d, F); k = q - mF + (1 if F == 1 else 0)
        R = q if RANK[B] > RANK[F] else q + 1; kR = R - mB
        opening = len(hist) == 1
        opp_bids = [h for h in hist if h[0] != me]
        # opening read: their first bid q0 of G shows ~q0 of G (q0+1 for 'under' openers)
        shown = 0
        if s.read_open and hist[0][0] != me and hist[0][2] == F and F != 1:
            shown = hist[0][1] + (1 if (opp in s.under) else 0)
        if R > TOTAL and (F == 1 or q + 1 > TOTAL): return ('c',)
        # 1) read: bid on their opening face is (nearly) proven true if q <= shown + mF
        if shown and q <= shown + mF and not opening:
            pass  # do not challenge; fall to raise logic
        elif shown and q > shown + mF + s.read_slack and not opening:
            return ('c',)
        if k >= 5 or R > TOTAL: return ('c',)
        if mB >= 3 and k <= s.s3 - 0 and kR <= s.s3:
            nq = max(R, mB) if s.jump else R
            return ('b', nq, B)
        # FOLLOW their face
        if F != 1 and mF >= s.follow_m and q + 1 <= TOTAL and (k <= s.follow_k or (opening and s.open_k3 and k == 3)):
            # prefer B if it needs no more of their dice than following
            if kR <= (q + 1 - mF) and R <= TOTAL and B != F: return ('b', R, B)
            return ('b', q + 1, F)
        if k >= s.T4:
            if (opening and kR <= 1) or kR <= s.k4kR: return ('b', R, B)
            return ('c',)
        if k == 3: return ('b', R, B) if kR <= s.k3kR else ('c',)
        return ('b', R, B) if kR <= s.k2kR else ('c',)

class Rules2:
    """BEST-prompt (distilled from the Bayesian bot). See prompt text for the plain-words version."""
    def __init__(s, open4=1, ko4=1, c3=3, c3nF=2, c2=4, fb=1, tieF=True, fjump_open=1, vjump=False, open2='exact', name=None):
        s.open4, s.ko4, s.c3, s.c3nF, s.c2, s.fb, s.tieF, s.fjo, s.vjump, s.open2 = open4, ko4, c3, c3nF, c2, fb, tieF, fjump_open, vjump, open2
        s.name = name or 'BEST-prompt'
    def act(s, d, hist, me, opp=None, rng=None):
        B = best_face(d); mB = cnt(d, B)
        last = (hist[-1][1], hist[-1][2]) if hist else None
        if not last:
            if mB >= 4: return ('b', mB - s.open4, B)
            if s.open2 == 'exact' or mB >= 3: return ('b', max(1, mB), B)
            # bluff open: 3 of my weakest face
            lo = min(range(2, 7), key=lambda x: (cnt(d, x), -x)); return ('b', 3, lo)
        q, F = last; mF = cnt(d, F); k = q - mF + (F == 1)
        R = q if RANK[B] > RANK[F] else q + 1; kR = R - mB
        opening = len(hist) == 1
        nF = sum(1 for h in hist if h[0] != me and h[2] == F)
        # raise candidates
        cands = []
        if R <= TOTAL: cands.append((kR, 0 if not s.tieF else 1, ('b', R, B)))
        if F != 1 and F != B:
            jf = s.fjo if (opening and mF >= 2) else 0
            qf = min(TOTAL, q + 1 + jf)
            if q + 1 <= TOTAL: cands.append((qf - mF - (s.fb if nF >= 1 else 0), 0 if s.tieF else 1, ('b', qf, F)))
        if F == B and q + 1 <= TOTAL:
            jf = s.fjo if (opening and mF >= 2) else 0
            qf = min(TOTAL, q + 1 + jf); cands.append((qf - mF - (s.fb if nF >= 1 else 0), 0, ('b', qf, F)))
        if not cands: return ('c',)
        need, _, bid = min(cands, key=lambda c: (c[0], c[1]))
        if s.vjump and bid[2] == B and mB > bid[1] and not (F == B): bid = ('b', mB, B)
        if q >= TOTAL or k >= 5: return ('c',)
        if k >= 4: return bid if (opening and kR <= s.ko4) else ('c',)
        if k == 3:
            if nF >= s.c3nF or need >= s.c3: return ('c',)
            return bid
        if need >= s.c2: return ('c',)
        return bid

class Rules3:
    """BEST-prompt v3: 'ride their face'. Encodes exactly the site prompt text (prompt_best.txt)."""
    def __init__(s, open4=1, open2='exact', ko4=1, k3nF=2, k3fol_m=1, k3kR=1, jump_k=1, jump_open_only=False, k2fol_m=1,
                 k2kR=2, fol0=False, s3=False, s3kR=3, s3m=3, late_jump_k=-9, open_jump2_k=-9, k4q=0, k3q=99, safe_ids=(), name=None):
        s.__dict__.update({k: v for k, v in locals().items() if k != 's'}); s.name = name or 'BEST-prompt'
    def act(s, d, hist, me, opp=None, rng=None):
        if opp in s.safe_ids and not getattr(s, '_inner', False):
            if not hasattr(s, '_safe'):
                kw = {k: v for k, v in s.__dict__.items() if k not in ('name', 'safe_ids')}; kw.update(open2='exact', k2fol_m=1, k3fol_m=1)
                s._safe = Rules3(**kw); s._safe._inner = True
            return s._safe.act(d, hist, me, opp)
        B = best_face(d); mB = cnt(d, B)
        last = (hist[-1][1], hist[-1][2]) if hist else None
        if not last:
            if mB >= 4: return ('b', mB - s.open4, B)
            if s.open2 == 'exact' or mB >= 3: return ('b', max(1, mB), B)
            lo = min(range(2, 7), key=lambda x: (cnt(d, x), -x)); return ('b', 3, lo)
        q, F = last; mF = cnt(d, F); k = q - mF + (F == 1)
        R = q if RANK[B] > RANK[F] else q + 1; kR = R - mB
        opening = len(hist) == 1
        nF = sum(1 for h in hist if h[0] != me and h[2] == F)
        RB = ('b', R, B) if R <= TOTAL else ('c',)
        if q >= TOTAL or k >= 5: return ('c',)
        if s.s3 and mB >= s.s3m and k <= 3 and kR <= s.s3kR and mB > mF: return RB
        if k >= 4 and q >= s.k4q: return RB if (opening and kR <= s.ko4) else ('c',)
        if k >= 3:
            if nF >= s.k3nF or q >= s.k3q: return ('c',)
            if F != 1 and mF >= s.k3fol_m and q + 1 <= TOTAL: return ('b', q + 1, F)
            return RB if kR <= s.k3kR else ('c',)
        # k <= 2
        if F != 1 and (mF >= s.k2fol_m or s.fol0) and q + 1 <= TOTAL:
            j = 1 if (k <= s.jump_k and (opening or not s.jump_open_only)) else 0
            if not opening and k <= s.late_jump_k: j = 1
            if opening and k <= s.open_jump2_k: j = 2
            return ('b', min(TOTAL, q + 1 + j), F)
        return RB if kR <= s.k2kR else ('c',)
