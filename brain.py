#!/usr/bin/env python3
"""Decide step: policy (FT rev 33219) -> hard guard (guard.py, always overrides) -> legality check.
Never raises: any error falls back to the guard pick, then to a trivial safe move."""
import sys, time, json
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))+"/ft_brain5")
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import guard, policy
ME = 5823

def legal_names(legal): return {a.get("action") for a in (legal or [])}

def is_legal(move, st, legal):
    names = legal_names(legal)
    if move["action"] not in names: return False
    if move["action"] == "challenge": return True
    q, f = move["params"]["quantity"], move["params"]["face"]
    tot = int(st.get("total_dice_count") or 10)
    if not (1 <= q <= tot and 1 <= f <= 6): return False
    lb = st.get("last_bid")
    if lb:
        lq, lf = int(lb["quantity"]), int(lb.get("face", lb.get("face_value")))
        return q > lq or (q == lq and policy.RANK[f] > policy.RANK[lf])
    return True

def guard_pick(st, a=None):
    a = a or guard.analyze(st); r = a["rec"]
    if r is None or r[0] == "challenge": return {"action": "challenge"}
    return {"action": "bid", "params": {"quantity": r[1]["q"], "face": r[1]["f"]}}

def trivial(st, legal):
    d = list(st.get("your_dice") or [])
    names = legal_names(legal); lb = st.get("last_bid")
    if lb and "challenge" in names:
        q, f = int(lb["quantity"]), int(lb.get("face", lb.get("face_value")))
        if q - policy.mine(d, f) >= 3: return {"action": "challenge"}
    B = max(range(2, 7), key=lambda x: (policy.mine(d, x), x))
    if not lb: return {"action": "bid", "params": {"quantity": 1, "face": B}}
    q, f = int(lb["quantity"]), int(lb.get("face", lb.get("face_value")))
    nq = q if policy.RANK[B] > policy.RANK[f] else q + 1
    if nq <= int(st.get("total_dice_count") or 10): return {"action": "bid", "params": {"quantity": nq, "face": B}}
    return {"action": "challenge"}

def norm(st):
    """Server slim state may carry recent_bids instead of bid_history; unify so policy and guard see the same history."""
    st = dict(st or {}); st["my_agent_id"] = ME
    h = st.get("bid_history") or st.get("recent_bids") or []
    st["bid_history"] = h; st["recent_bids"] = h
    if not st.get("last_bid") and h:
        st["last_bid"] = {"quantity": h[-1]["quantity"], "face": h[-1].get("face_value", h[-1].get("face"))}
    return st

def decide(st, legal):
    """Returns (move, info dict). info has source, rule, guard reason, decide_ms."""
    t0 = time.monotonic(); st = norm(st)
    info = {}
    try:
        pm, rule = policy.decide(st.get("your_dice") or [], st.get("bid_history") or [], ME, int(st.get("total_dice_count") or 10))
        info.update(policy_move=pm, rule=rule)
    except Exception as e:
        pm = None; info["policy_err"] = repr(e)[:120]
    move = None
    try:
        a = guard.analyze(st)
        if pm is not None:
            ok, why, safer, _ = _check(st, pm, a)
            info["guard"] = why
            if ok and is_legal(pm, st, legal): move, info["source"] = pm, "policy"
        if move is None:
            g = guard_pick(st, a)
            if is_legal(g, st, legal): move, info["source"] = g, "guard"
    except Exception as e:
        info["guard_err"] = repr(e)[:120]
        if pm is not None and is_legal(pm, st, legal): move, info["source"] = pm, "policy(guard_err)"
    if move is None:
        move, info["source"] = trivial(st, legal), "trivial"
    info["hist_len"] = len(st["bid_history"])
    info["decide_ms"] = round((time.monotonic() - t0) * 1000)
    return move, info

def _check(st, move, a):
    # guard.check recomputes analyze(); reuse ours for speed
    orig = guard.analyze
    guard.analyze = lambda s: a
    try: return guard.check(st, move)
    finally: guard.analyze = orig
