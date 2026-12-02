#!/usr/bin/env python3
"""Deterministic Liar's Dice policy = Supero13 Pirate-style prompt rev 29251 (PROMPT_rev29251.txt;
Supero13 614-432 over 1046 games, reached #2). Pure function, no LLM, no network. guard.py overrides it in koko.py.
Order 2<3<4<5<6<1; 1s wild for 2-6; never bid face 1."""
RANK = {2: 0, 3: 1, 4: 2, 5: 3, 6: 4, 1: 5}
TOTAL = 10

def mine(d, f): return d.count(1) if f == 1 else d.count(f) + d.count(1)

def _bid(q, f, why): return {"action": "bid", "params": {"quantity": int(q), "face": int(f)}}, why
def _ch(why): return {"action": "challenge"}, why

def decide(dice, hist, me, total=TOTAL):
    """dice: my 5 dice. hist: bid_history list (agent_id, quantity, face_value). me: my agent id.
    Returns (move, rule_tag)."""
    d = list(dice)
    B = max(range(2, 7), key=lambda x: (mine(d, x), x)); mB = mine(d, B)
    if not hist:
        return _bid(max(1, mB), B, "1:open mine(B) of B")
    last = hist[-1]; q = int(last["quantity"]); F = int(last.get("face_value", last.get("face")))
    mF = mine(d, F)
    k = q - mF + (1 if F == 1 else 0)
    R = q if RANK[B] > RANK[F] else q + 1
    kR = R - mB
    opp = [h for h in hist if h.get("agent_id") != me]
    opening = len(hist) == 1
    if k >= 5 or R > total: return _ch(f"2:k={k} R={R}")
    if mB >= 3 and k <= 3: return _bid(R, B, f"3:R kR={kR}") if kR <= 4 else _ch(f"3:kR={kR}")
    if F != 1 and mF >= 1 and q + 1 <= total and (k <= 2 or (opening and k == 3)):
        return _bid(q + 1, F, f"4:follow k={k}")
    if F != 1 and mF >= 2 and k <= 3 and sum(1 for h in opp if int(h.get("face_value", h.get("face"))) == F) >= 2:
        if q + 1 <= total and (q + 1) - mF <= 2: return _bid(q + 1, F, "5:twice-face")
    if k >= 4:
        return _ch(f"6:k={k}")
    if k == 3:  # prompt example "2,5,2,5,3 vs opening 3 sixes -> 4 fives": opening k=3 allows kR<=2
        return _bid(R, B, f"7:kR={kR}") if (kR <= 1 or (opening and kR <= 2)) else _ch(f"7:kR={kR}")
    return _bid(R, B, f"8:kR={kR}") if kR <= 2 else _ch(f"8:kR={kR}")
