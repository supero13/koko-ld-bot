#!/usr/bin/env python3
"""HARD move guard for FT hand-play (Liar's Dice, 2x5 dice, 1s wild for 2-6).
Bayesian model: enumerate all 7776 opponent hands, weight each by how likely this opponent's
visible behaviour is (its bids' 'need' by context + its decisions to raise instead of calling),
using profiles.json (public revealed hands). Never acts; never reads tokens.
CLI:  guard.py show            -> analysis of latest.json
      guard.py check '<move>'  -> exit 0 allowed, exit 2 refused (prints reason + safer move)
"""
import json, sys, itertools, os
from pathlib import Path
D = Path(__file__).resolve().parent
RANK = {2: 0, 3: 1, 4: 2, 5: 3, 6: 4, 1: 5}
FACES = [2, 3, 4, 5, 6, 1]
PROF = json.load(open(D / "profiles.json"))
HANDS = list(itertools.product(range(1, 7), repeat=5))
LIKELY = 0.50; CHAL_SHOUT = 0.40

def cnt(d, f): return d.count(1) if f == 1 else d.count(f) + d.count(1)

def _p(hist, x, lo=-4, hi=7, a=0.5):
    hist = {int(k): v for k, v in (hist or {}).items()}
    tot = sum(hist.values()) + a * (hi - lo + 1)
    return (hist.get(x, 0) + a) / tot

def prof(oid):
    p = PROF.get(str(oid))
    if not p or p.get("n", 0) < 15: p = PROF["default"]
    return p

def p_call(pr, k):
    r = {int(a): b for a, b in pr["raised"].items()}; c = {int(a): b for a, b in pr["called"].items()}
    kk = max(-3, min(k, 6)); rr, cc = r.get(kk, 0), c.get(kk, 0)
    if rr + cc < 3:  # thin data: fall back to pooled
        r2 = {int(a): b for a, b in PROF["default"]["raised"].items()}; c2 = {int(a): b for a, b in PROF["default"]["called"].items()}
        rr, cc = rr + r2.get(kk, 0), cc + c2.get(kk, 0)
    return min(0.97, max(0.03, (cc + 0.25) / (rr + cc + 0.5)))

def posterior(st):
    me = st.get("my_agent_id") or 586
    oid = st.get("opponent_agent_id"); pr = prof(oid)
    H = st.get("recent_bids") or st.get("bid_history") or []
    W = []
    for h in HANDS:
        w = 1.0; own = []
        for i, b in enumerate(H):
            if b.get("agent_id") == me: continue
            q, f = int(b["quantity"]), int(b.get("face_value", b.get("face")))
            if b.get("is_auto"): own.append(f); continue
            ctx = "open" if i == 0 else ("repeat_own_face" if f in own else ("first_response" if not own else "new_face"))
            w *= _p(pr[ctx], q - cnt(h, f))
            if i > 0:  # it raised instead of calling our previous bid
                pb = H[i - 1]; pf = int(pb.get("face_value", pb.get("face")))
                w *= 1 - p_call(pr, int(pb["quantity"]) - cnt(h, pf) + (1 if pf == 1 else 0))
            own.append(f)
        W.append(w)
    s = sum(W) or 1.0
    return [w / s for w in W], pr

def legal_bids(last, total=10):
    out = []
    for q in range(1, total + 1):
        for f in FACES:
            if not last or q > last[0] or (q == last[0] and RANK[f] > RANK[last[1]]): out.append((q, f))
    return out

def analyze(st):
    d = list(st.get("your_dice") or []); total = int(st.get("total_dice_count") or 10)
    lb = st.get("last_bid"); H = st.get("recent_bids") or st.get("bid_history") or []
    if lb: last = (int(lb["quantity"]), int(lb.get("face", lb.get("face_value"))))
    elif H: last = (int(H[-1]["quantity"]), int(H[-1]["face_value"]))
    else: last = None
    W, pr = posterior(st)
    mine = {f: cnt(d, f) for f in FACES}
    # distribution of opponent count per face
    dist = {f: [0.0] * 6 for f in FACES}
    for w, h in zip(W, HANDS):
        if w:
            for f in FACES: dist[f][cnt(h, f)] += w
    exp_opp = {f: sum(i * p for i, p in enumerate(dist[f])) for f in FACES}
    def ptrue(q, f):
        need = q - mine[f]
        return 1.0 if need <= 0 else sum(dist[f][need:]) if need <= 5 else 0.0
    def pscore(q, f):  # P(true) if it calls now, else ~coin-flip continuation
        tot = 0.0
        for w, h in zip(W, HANDS):
            if not w: continue
            c = cnt(h, f); k = q - c + (1 if f == 1 else 0); pc = p_call(pr, k)
            tot += w * (pc * (1.0 if mine[f] + c >= q else 0.0) + (1 - pc) * 0.5)
        return tot
    bids = [b for b in legal_bids(last, total) if b[1] != 1 or True]
    rows = []
    for q, f in bids:
        pt = ptrue(q, f)
        if pt <= 0.02 and q > mine[f]: continue
        support = mine[f] + int(exp_opp[f] + 1e-9)
        rows.append({"q": q, "f": f, "p_true": pt, "guaranteed": mine[f] >= q, "support": support,
                     "over_support": q - support})
    chal_p = (1 - ptrue(*last)) if last else None
    allowed = [r for r in rows if (r["guaranteed"] or r["p_true"] >= LIKELY) and r["over_support"] <= 1 and r["f"] != 1]
    for r in allowed: r["score"] = pscore(r["q"], r["f"])
    forced = not allowed
    best = None
    if forced:  # least-bad bid by computed win chance (true-if-called + ~50% if they raise instead)
        lim = (last[0] + 2) if last else 3
        cand = []
        for q, f in bids:
            if f == 1 or q > lim: continue
            r = next((x for x in rows if x["q"] == q and x["f"] == f), None) or {"q": q, "f": f, "p_true": ptrue(q, f), "guaranteed": False,
                     "support": mine[f] + int(exp_opp[f] + 1e-9), "over_support": q - mine[f] - int(exp_opp[f] + 1e-9)}
            r["score"] = pscore(q, f); cand.append(r)
            if r not in rows: rows.append(r)
        best = max(cand, key=lambda r: (r["score"], r["p_true"])) if cand else None
    rec = None
    if last and chal_p is not None and chal_p >= 1 - CHAL_SHOUT:
        rec = ("challenge", f"CHALLENGE: their {last[0]}x{last[1]} is only {1-chal_p:.0%} likely true")
    elif allowed:
        b = max(allowed, key=lambda r: (r["score"], r["p_true"], -r["q"]))
        rec = ("bid", b)
    elif forced and best:
        if chal_p is not None and chal_p > best["score"]: rec = ("challenge", f"FORCED: CHALLENGE (win {chal_p:.0%}) beats best bid {best['q']}x{best['f']} (win~{best['score']:.0%})")
        else: rec = ("bid", best)
    return {"mine": mine, "exp_opp": exp_opp, "last": last, "chal_win": chal_p, "rows": rows, "allowed": allowed,
            "forced": forced, "rec": rec, "best_forced": best}

def fmt(a):
    m = a["mine"]; out = []
    out.append("MY COUNTS (1s wild): " + " ".join(f"{f}s={m[f]}" for f in FACES) +
               " | opp exp: " + " ".join(f"{f}:{a['exp_opp'][f]:.1f}" for f in FACES))
    g = {}
    for r in a["rows"]:
        if r["guaranteed"] and r["f"] != 1: g.setdefault(r["f"], []).append(r["q"])
    out.append("GUARANTEED-TRUE legal bids: " + (", ".join(f"{min(v)}-{max(v)}x{f}" for f, v in g.items()) or "none"))
    lk = sorted([r for r in a["allowed"] if not r["guaranteed"]], key=lambda r: -r["p_true"])[:6]
    out.append("LIKELY-TRUE (>=50%): " + (", ".join(f"{r['q']}x{r['f']} {r['p_true']:.0%}" for r in lk) or "none"))
    if a["last"]:
        pt = 1 - a["chal_win"]
        tag = "CHALLENGE" if pt <= CHAL_SHOUT else "do not challenge"
        out.append(f"THEIR BID {a['last'][0]}x{a['last'][1]}: P(true)={pt:.0%} -> {tag} (challenge wins {a['chal_win']:.0%})")
    if a["forced"]:
        b = a["best_forced"]
        out.append("NO safe bid: FORCED mode (challenge vs least-bad bid by win chance)" + (f"; least-bad bid {b['q']}x{b['f']} P(true) {b['p_true']:.0%} win~{b['score']:.0%}" if b else ""))
    r = a["rec"]
    if r: out.append("GUARD PICK: " + (r[1] if r[0] == "challenge" else f"bid {r[1]['q']}x{r[1]['f']} (P true {r[1]['p_true']:.0%}, score {r[1].get('score',0):.2f})"))
    return "\n".join(out)

def check(st, move):
    a = analyze(st)
    act = move.get("action")
    pick = a["rec"]
    safer = ("challenge" if pick and pick[0] == "challenge" else (f"bid {pick[1]['q']}x{pick[1]['f']}" if pick else "?"))
    if act == "challenge":
        if not a["last"]: return False, "no bid to challenge", safer, a
        pt = 1 - a["chal_win"]
        if pt <= 0.5: return True, f"challenge ok (their bid {pt:.0%} true)", safer, a
        if a["forced"] and a["best_forced"] and a["chal_win"] >= a["best_forced"]["score"]:
            return True, "forced: challenge is the least-bad move", safer, a
        return False, f"REFUSED: their bid is {pt:.0%} likely true; a safer move exists", safer, a
    p = move.get("params") or {}; q, f = int(p.get("quantity")), int(p.get("face"))
    row = next((r for r in a["rows"] if r["q"] == q and r["f"] == f), None)
    if a["last"] and not (q > a["last"][0] or (q == a["last"][0] and RANK[f] > RANK[a["last"][1]])):
        return False, "REFUSED: not a legal raise", safer, a
    if a["last"] and (1 - a["chal_win"]) <= CHAL_SHOUT:
        return False, f"REFUSED: their bid is only {1-a['chal_win']:.0%} likely true -> CHALLENGE", "challenge", a
    if any(r["q"] == q and r["f"] == f for r in a["allowed"]):
        if pick and pick[0] == "bid" and pick[1]["p_true"] - row["p_true"] >= 0.15:
            return False, f"REFUSED: {q}x{f} is {row['p_true']:.0%} but {pick[1]['q']}x{pick[1]['f']} is {pick[1]['p_true']:.0%} (clearly safer)", safer, a
        return True, f"bid ok ({'guaranteed' if row['guaranteed'] else f'{row['p_true']:.0%} likely'})", safer, a
    if a["forced"]:
        b = a["best_forced"]
        if b and b["q"] == q and b["f"] == f and not (a["chal_win"] is not None and a["chal_win"] > b["score"]):
            return True, "forced: least-bad bid", safer, a
    why = (f"P(true)={row['p_true']:.0%}" if row else "P(true)~0%") + (f", {row['over_support']} over counted support {row['support']}" if row else "")
    return False, f"REFUSED: {q}x{f} not guaranteed/likely-true ({why})", safer, a

def _state():
    v = json.loads((D / "latest.json").read_text()); st = dict(v.get("state") or {})
    st.setdefault("my_agent_id", 586); return st

if __name__ == "__main__":
    if sys.argv[1:2] == ["show"]:
        print(fmt(analyze(_state())))
    elif sys.argv[1:2] == ["check"]:
        ok, why, safer, a = check(_state(), json.loads(sys.argv[2]))
        print(("ALLOWED: " if ok else "") + why + ("" if ok else f" | SAFER MOVE: {safer}"))
        sys.exit(0 if ok else 2)
