#!/usr/bin/env python3
"""BEST-code decide step for the local hand-play loop (drop-in alternative to /workspace/koko-hand/brain.decide).
NOT wired into any running loop. Usage from a loop:
    sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))); import best_decide
    move, info = best_decide.decide(state, legal, me=5823)
state: server slim state (your_dice, recent_bids or bid_history as dicts {agent_id,quantity,face_value} or lists [agent,q,f],
       last_bid, total_dice_count, opponent_agent_id optional). legal: list of {"action": ...} or names.
Logic: Bayes2 (posterior over the opponent's 7776 hands from its fitted profile, 2-ply look-ahead).
Optional guard.py cross-check (FT hard guard) is reported in info['guard'] but does not override (set USE_GUARD=True to let it veto
challenges of bids it rates >50% true). Never raises: falls back to a simple safe move. No network, no tokens."""
import sys, time
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from bayes import Bayes2
from ldcore import cnt, RANK, TOTAL, best_face
_B = Bayes2(gamma=0.45, per_opp=True)
# Big Josh (5810) counter, 2026-12-01: same Bayes2, Big Josh-specific opponent model (see /workspace/haloarena-strategy/bigjosh).
try:
    sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))+'/../bigjosh'); import bj_counter
    _B = bj_counter.CounterBayes2(bj_table='table_bj_allopp', gamma=0.45, per_opp=True)
except Exception:
    bj_counter = None
USE_GUARD = False
def _hist(st, me):
    h = st.get('bid_history') or st.get('recent_bids') or []
    out = []
    for b in h:
        if isinstance(b, (list, tuple)): a, q, f = b[0], b[1], b[2]
        else: a, q, f = b.get('agent_id'), b.get('quantity'), b.get('face_value', b.get('face'))
        out.append((0 if int(a) == int(me) else 1, int(q), int(f)))
    return out
def _opp(st, me):
    o = st.get('opponent_agent_id')
    if o: return int(o)
    for b in st.get('bid_history') or st.get('recent_bids') or []:
        a = b[0] if isinstance(b, (list, tuple)) else b.get('agent_id')
        if int(a) != int(me): return int(a)
    return None
def _names(legal): return {(a.get('action') if isinstance(a, dict) else a) for a in (legal or [])}
def decide(st, legal, me=5823):
    t0 = time.monotonic(); info = {'source': 'best_code'}
    d = list(st.get('your_dice') or []); H = _hist(st, me); opp = _opp(st, me); names = _names(legal); ev = []
    if bj_counter is not None and bj_counter.is_bj(opp, st.get('opponent_name')):
        opp = bj_counter.BJ_ID; info['source'] = 'best_code+bj'
    try:
        ev = _B.evaluate(d, H, 0, opp)
        a = ev[0][1]; info['top'] = [(round(v, 3), m) for v, m, _ in ev[:3]]
    except Exception as e:
        info['err'] = repr(e)[:120]
        a = ('c',) if H else ('b', max(1, cnt(d, best_face(d))), best_face(d))
    if a[0] == 'c' and ('challenge' not in names or not H):
        a = next((m for _, m, _ in ev if m[0] == 'b'), ('b', 1, best_face(d)))
    if USE_GUARD and a[0] == 'c':
        try:
            sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))+'/../ft_brain5'); import guard
            g = dict(st); g['my_agent_id'] = me
            ok, why, safer, _ = guard.check(g, {'action': 'challenge'}); info['guard'] = why
            if not ok: a = next(m for _, m, _ in ev if m[0] == 'b')
        except Exception as e: info['guard_err'] = repr(e)[:80]
    move = {'action': 'challenge'} if a[0] == 'c' else {'action': 'bid', 'params': {'quantity': int(a[1]), 'face': int(a[2])}}
    info['decide_ms'] = round((time.monotonic() - t0) * 1000)
    return move, info
if __name__ == '__main__':
    st = {'your_dice': [5, 6, 4, 4, 6], 'recent_bids': [[5765, 5, 4], [5823, 6, 4], [5765, 6, 6]], 'total_dice_count': 10}
    print(decide(st, ['challenge', 'bid'], me=5823))
    print(decide({'your_dice': [2, 2, 1, 5, 3], 'recent_bids': []}, ['bid'], me=5823))
