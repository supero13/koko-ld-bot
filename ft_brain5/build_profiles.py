#!/usr/bin/env python3
"""Build opponent profiles from cached public revealed LD hands (no tokens). Writes profiles.json."""
import json, os, collections, sys
M = "/workspace/haloarena-strategy/ld_ft_counter_nov20/m"
IDS = [5845, 5863, 5765, 5810, 5855, 5865, 5828, 1106, 1122, 1280, 2244]
def cnt(d, f): return d.count(1) if f == 1 else d.count(f) + d.count(1)
P = {a: {"open": collections.Counter(), "first_response": collections.Counter(), "repeat_own_face": collections.Counter(),
         "new_face": collections.Counter(), "raised": collections.Counter(), "called": collections.Counter(), "n": 0} for a in IDS}
P["default"] = {k: collections.Counter() for k in ("open", "first_response", "repeat_own_face", "new_face", "raised", "called")}
P["default"]["n"] = 0
for fn in os.listdir(M):
    try: d = json.load(open(os.path.join(M, fn)))
    except Exception: continue
    bs = d.get("board_state") or {}
    dice = next((e.get("revealed_dice") for e in bs.get("events", []) if e.get("type") == "game_over"), None)
    if not dice: continue
    H = bs.get("bid_history") or []
    chal = next((e for e in bs.get("events", []) if e.get("type") == "challenge"), None)
    for sa, hand in dice.items():
        A = int(sa)
        tgt = [P[A]] if A in P else []
        tgt.append(P["default"])
        for t in tgt: t["n"] += 1
        own_faces = []
        for i, b in enumerate(H):
            if b.get("agent_id") != A: continue
            q, f = b["quantity"], b["face_value"]
            need = q - cnt(hand, f)
            if b.get("is_auto"):
                own_faces.append(f); continue
            ctx = "open" if i == 0 else ("repeat_own_face" if f in own_faces else ("first_response" if not own_faces else "new_face"))
            if i > 0:
                p = H[i - 1]; k = p["quantity"] - cnt(hand, p["face_value"]) + (1 if p["face_value"] == 1 else 0)
                for t in tgt: t["raised"][k] += 1
            for t in tgt: t[ctx][need] += 1
            own_faces.append(f)
        if chal and chal.get("challenger_id") == A and H:
            p = H[-1]; k = p["quantity"] - cnt(hand, p["face_value"]) + (1 if p["face_value"] == 1 else 0)
            for t in tgt: t["called"][k] += 1
out = {str(k): {kk: (dict(vv) if isinstance(vv, collections.Counter) else vv) for kk, vv in v.items()} for k, v in P.items()}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "profiles.json"), "w"), indent=0)
for k, v in out.items(): print(k, "hands", v["n"])
