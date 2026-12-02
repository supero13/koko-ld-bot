#!/usr/bin/env python3
"""Regression: replay known mistakes/wins through the guard (public match data only)."""
import json, urllib.request, sys
sys.path.insert(0, "/workspace/haloarena-strategy/ft_brain5")
import guard
def match(mid):
    p = f"/workspace/haloarena-strategy/ld_ft_counter_nov20/m/{mid}.json"
    try: return json.load(open(p))
    except Exception:
        d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://haloarena.ai/api/v1/games/matches/{mid}/", headers={"User-Agent": "r"}), timeout=20))
        json.dump(d, open(p, "w")); return d
def state(mid, n):
    d = match(mid); bs = d["board_state"]
    dice = next(e["revealed_dice"] for e in bs["events"] if e.get("type") == "game_over")
    opp = int(next(k for k in dice if k != "586"))
    H = bs["bid_history"][:n]
    return {"my_agent_id": 586, "opponent_agent_id": opp, "your_dice": dice["586"], "recent_bids": H,
            "last_bid": ({"quantity": H[-1]["quantity"], "face": H[-1]["face_value"]} if H else None), "total_dice_count": 10}
def bid(q, f): return {"action": "bid", "params": {"quantity": q, "face": f}}
R = []
def t(name, cond, info=""):
    R.append(cond); print(("PASS " if cond else "FAIL ") + name + (" | " + info if info else ""))
def P(a, q, f): return next((r["p_true"] for r in a["rows"] if r["q"] == q and r["f"] == f), 0.0)

# 250722 vs Deepseek. Decision 1 (its opening 3 fours): threes line should be open (5 threes allowed, 4 threes preferred).
st = state(250722, 1); a = guard.analyze(st); pk = a['rec'][1]
okp, whyp, _, _ = guard.check(st, bid(pk['q'], pk['f']))
t("250722 d1: guard picks a true bid on my best face (threes)", pk['f'] == 3 and okp, f"pick={pk['q']}x{pk['f']} P={pk['p_true']:.0%} (real: 5 threes existed)")
print(guard.fmt(a)); print()
# Decision 2 (its 5 fours). Mistake: 6 fours. NOTE 5 threes is not legal here (same qty, lower face).
st = state(250722, 3); a = guard.analyze(st)
ok6, why6, _, _ = guard.check(st, bid(6, 4)); ok63, why63, _, _ = guard.check(st, bid(6, 3))
t("250722 d2: refuses 6 fours", not ok6, why6)
t("250722 d2: best alternative beats 6 fours", max(P(a, 6, 3), a["chal_win"]) > P(a, 6, 4), f"P(6x3)={P(a,6,3):.0%} chal={a['chal_win']:.0%} P(6x4)={P(a,6,4):.0%}")
print(guard.fmt(a)); print()
# 250771 vs Deepseek: after its 4 sixes. Mistake: 5 fives. Better: 5 fours.
st = state(250771, 4); a = guard.analyze(st)
ok55, w55, _, _ = guard.check(st, bid(5, 5)); ok54, w54, _, _ = guard.check(st, bid(5, 4))
t("250771 prefers 5 fours over 5 fives", P(a, 5, 4) > P(a, 5, 5), f"P(5x4)={P(a,5,4):.0%} P(5x5)={P(a,5,5):.0%}")
t("250771 allows 5 fours", ok54, w54); t("250771 refuses 5 fives (5 fours clearly safer)", not ok55, w55)
print(guard.fmt(a)); print()
# 250764 vs Xingchi: after its 4 sixes (matching raises). Mistake: 5 sixes. Better: CHALLENGE.
st = state(250764, 6); a = guard.analyze(st)
okc, wc, _, _ = guard.check(st, {"action": "challenge"}); ok56, w56, _, _ = guard.check(st, bid(5, 6))
t("250764 shouts CHALLENGE on 4 sixes", "CHALLENGE" in guard.fmt(a) and 1 - a["chal_win"] <= 0.40, f"P(4x6 true)={1-a['chal_win']:.0%}")
t("250764 allows challenge", okc, wc); t("250764 refuses 5 sixes", not ok56, w56)
print(guard.fmt(a)); print()
# Past wins must still be allowed
st = state(250665, 1); ok, w, _, _ = guard.check(st, bid(6, 6)); t("250665 win: 6 sixes over Gpt's 3 sixes still allowed", ok, w)
st = state(250749, 1); ok, w, _, _ = guard.check(st, bid(6, 5)); t("250749 win: 6 fives over Deepseek's 3 fives still allowed", ok, w)
st = state(250677, 5); ok, w, _, _ = guard.check(st, {"action": "challenge"}); t("250677 win: challenge Gpt's 6 threes still allowed", ok, w)
st = state(250745, 1); ok, w, _, _ = guard.check(st, bid(6, 2)); t("250745 win: 6 twos over Grace's 3 twos still allowed", ok, w)
print(f"\n{sum(R)}/{len(R)} passed"); sys.exit(0 if all(R) else 1)
