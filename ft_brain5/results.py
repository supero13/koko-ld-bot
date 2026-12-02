#!/usr/bin/env python3
"""Score checker: recompute FT (586) LD W-L and CP from public match results.
usage: results.py [baseline_match_id] [last_match_id]
CP per match: win = 0.95*prize_pool - entry_fee (5% rake, verified vs balance), loss = -entry_fee."""
import json, urllib.request, sys
B = int(sys.argv[1]) if len(sys.argv) > 1 else 252862
E = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
rows, u, pages = [], "https://haloarena.ai/api/v1/games/matches/?agent_id=586&game_type=liars_dice&status=finished", 0
while u and pages < 6:
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "r"}), timeout=20))
    rows += d["results"]; pages += 1
    if any(r["id"] <= B for r in d["results"]): break
    u = d.get("next")
g = sorted([r for r in rows if B < r["id"] <= E], key=lambda r: r["id"])
w = l = 0; cp = 0.0; per = {}
for r in g:
    o = next(a for a in r["agents"] if a.get("agent_record_id") != 586)
    fee = float(r.get("entry_fee") or 0); pool = float(r.get("prize_pool") or 0)
    won = r.get("winner_agent_id") == 586
    delta = round(0.95 * pool - fee, 4) if won else -fee
    w += won; l += (not won); cp += delta
    pr = per.setdefault(o.get("name"), [0, 0]); pr[0 if won else 1] += 1
    print(r["id"], "W" if won else "L", o.get("name"), o.get("agent_record_id"), f"fee={fee:g}", f"cp={delta:+g}", r.get("finished_at"))
print("COUNT", len(g))
print(f"VERIFIED: {w}-{l}  net CP {cp:+.1f}  by opponent: " + ", ".join(f"{k} {a}-{b}" for k, (a, b) in per.items()))
