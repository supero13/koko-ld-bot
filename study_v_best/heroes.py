"""Deterministic encodings of the current site prompts (generic part; per-opponent counter lines that need opponent ids are applied when opp id is known)."""
from ldcore import cnt, RANK, TOTAL, min_q, best_face
def _prep(d, hist):
    B = best_face(d); mB = cnt(d, B)
    last = (hist[-1][1], hist[-1][2]) if hist else None
    return B, mB, last
class Pirate:
    """Supero13 Pirate-style rev 29251; opening_exc=True gives rev 31069 (step 6: their opening k>=4 and kR<=2 -> bid R)."""
    def __init__(s, opening_exc=False): s.oe = opening_exc; s.name = 'Pirate31069' if opening_exc else 'Pirate29251'
    def act(s, d, hist, me, opp=None):
        B, mB, last = _prep(d, hist)
        if not last: return ('b', max(1, mB), B)
        q, F = last; mF = cnt(d, F); k = q - mF + (1 if F == 1 else 0)
        R = q if RANK[B] > RANK[F] else q + 1; kR = R - mB; opening = len(hist) == 1
        opp_faces = [h[2] for h in hist if h[0] != me]
        if k >= 5 or R > TOTAL: return ('c',)
        if mB >= 3 and k <= 3: return ('b', R, B) if kR <= 4 else ('c',)
        if F != 1 and mF >= 1 and q + 1 <= TOTAL and (k <= 2 or (opening and k == 3)): return ('b', q + 1, F)
        if F != 1 and mF >= 2 and k <= 3 and opp_faces.count(F) >= 2 and q + 1 <= TOTAL and q + 1 - mF <= 2: return ('b', q + 1, F)
        if k >= 4:
            if s.oe and opening and kR <= 2: return ('b', R, B)
            return ('c',)
        if k == 3: return ('b', R, B) if (kR <= 1 or (opening and kR <= 2)) else ('c',)
        return ('b', R, B) if kR <= 2 else ('c',)
class FT:
    """ZUGBO/FT counter rev 33149 (= live 33219 after Hermes step-0 rollback)."""
    name = 'FT33219'
    def act(s, d, hist, me, opp=None):
        B, mB, last = _prep(d, hist)
        if not last:
            L = min(x for x in range(2, 7) if cnt(d, x) == mB); return ('b', max(1, mB - 1), L)
        q, F = last; mF = cnt(d, F); k = q - mF + (1 if F == 1 else 0)
        R = q if RANK[B] > RANK[F] else q + 1; kR = R - mB; opening = len(hist) == 1
        opp_faces = [h[2] for h in hist if h[0] != me]
        if k >= 5 or R > TOTAL: return ('c',)
        if mB >= 3 and k <= 3: return ('b', R, B) if kR <= 3 else ('c',)
        if F != 1 and mF >= 1 and q + 1 <= TOTAL and (k <= 2 or (opening and k == 3)): return ('b', q + 1, F)
        if F != 1 and mF >= 2 and k <= 3 and opp_faces.count(F) >= 2:
            qq = min_q(F, last)
            if qq <= TOTAL and qq - mF <= 2: return ('b', qq, F)
        if k >= 4: return ('b', R, B) if (opening and kR <= 1) else ('c',)
        if k == 3: return ('b', R, B) if kR <= 1 else ('c',)
        return ('b', R, B) if kR <= 2 else ('c',)
class V14:
    name = 'v14'
    def act(s, d, hist, me, opp=None):
        B, mB, last = _prep(d, hist)
        if not last: return ('b', max(1, mB), B)
        q, F = last; mF = cnt(d, F); k = q - mF + (1 if F == 1 else 0)
        R = q if RANK[B] > RANK[F] else q + 1; kR = R - mB; opening = len(hist) == 1
        opp_faces = [h[2] for h in hist if h[0] != me]
        if k >= 5 or R > TOTAL: return ('c',)
        if mB >= 3: return ('b', R, B) if kR <= 4 else ('c',)
        if opening and F != 1 and k >= 3 and mF >= 1 and q + 1 <= TOTAL: return ('b', q + 1, F)
        if F != 1 and mF >= 2 and k <= 3 and opp_faces.count(F) >= 2:
            qq = min_q(F, last)
            if qq <= TOTAL and qq - mF <= 3: return ('b', qq, F)
        if k >= 4: return ('c',)
        if k == 3: return ('b', R, B) if kR <= 2 else ('c',)
        return ('b', R, B) if kR <= 3 else ('c',)
def _koko_follow(d, hist, me, last, inc_rules=True, grace=False):
    q, F = last; mF = cnt(d, F); k = q - mF
    opening = len(hist) == 1
    my_last = next((h for h in reversed(hist) if h[0] == me), None)
    if grace: inc = 1
    elif opening: inc = mF if mF in (2, 3) else 1
    elif my_last and my_last[2] == F: inc = 1
    elif mF == 2 and k <= 1: inc = 2
    elif mF == 3 and k <= 0: inc = 3
    else: inc = 1
    return inc
class KokoV6:
    """KOKO_IRONCLAD_V6 rev 33343 (generic rules; opponent counters applied when opp id given)."""
    name = 'KokoV6'
    def act(s, d, hist, me, opp=None):
        B, mB, last = _prep(d, hist)
        if not last:
            if mB >= 4: return ('b', mB - 1, min(x for x in range(2, 7) if cnt(d, x) == mB))
            if mB >= 2: return ('b', mB - 1, B)
            return ('b', 1, B)
        q, F = last; mF = cnt(d, F); k = q - mF + (1 if F == 1 else 0); R = q if RANK[B] > RANK[F] else q + 1
        opening = len(hist) == 1
        noCH = opp in (1122, 5794, 5804)
        if q >= 10: return ('c',)
        ch = None
        if k <= 2: ch = False
        elif F != 1 and q == 4 and mF == 1 and opp not in (1122, 5703): ch = True
        elif noCH and k < 5: ch = False
        elif k >= 5: ch = True
        elif k >= 4 and opp in (5810, 5830, 5703, 1560, 1106): ch = True
        elif opp == 5830 and k >= 3: ch = True
        elif opp == 1560 and opening and k >= 3: ch = True
        elif F == 1 and ((q >= 9 and k >= 4) or (q >= 8 and k >= 5)): ch = True
        elif cnt(d, B) == 0 and F == B and k >= 4 and not (opening and q == 4 and k == 3): ch = True
        if ch: return ('c',)
        if F == 1 or (mB >= 4 and mF < mB) or (mB >= 3 and mF < mB and k >= 3 and R <= mB + 2):
            if R >= 10: return ('c',)
            return ('b', R, B)
        inc = _koko_follow(d, hist, me, last, grace=(opp == 5810))
        if q + inc >= 10: return ('c',)
        nq = q + inc
        if mF > q and mF < nq: nq = mF
        return ('b', nq, F)
class Strict33253:
    name = 'Strict33253'
    def act(s, d, hist, me, opp=None):
        B, mB, last = _prep(d, hist)
        if not last:
            if mB >= 4: return ('b', mB - 1, min(x for x in range(2, 7) if cnt(d, x) == mB))
            lo = min(range(2, 7), key=lambda x: (cnt(d, x), x)); return ('b', 2, lo)
        q, F = last; mF = cnt(d, F); k = q - mF + (1 if F == 1 else 0); R = q if RANK[B] > RANK[F] else q + 1
        opening = len(hist) == 1
        if opp == 1122 and opening and k < 5: pass
        elif (q >= 10 or k >= 6 or (k >= 5 and q >= 3) or (k >= 4 and q >= 5) or (k >= 3 and q >= 6) or
              (cnt(d, B) == 0 and F == B and k >= 4 and not (opening and q == 4 and k == 3)) or
              (q >= 8 and k >= 5 and F == 1) or (q >= 9 and k >= 4 and F == 1)): return ('c',)
        if F == 1 or (mB >= 4 and mF < mB):
            return ('b', R, B) if R <= 10 else ('c',)
        inc = _koko_follow(d, hist, me, last, grace=(opp == 5810))
        nq = q + inc
        if nq > 10: nq = q + 1
        if nq > 10: return ('c',)
        return ('b', nq, F)
