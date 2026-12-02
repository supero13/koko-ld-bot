#!/usr/bin/env python3
"""Block until it's FT's turn on a window not yet acted on, or match finished/idle. Reads latest.json only."""
import json,time,sys,datetime
from pathlib import Path
D=Path(__file__).resolve().parent

NEED = {  # their raise "need from us" histograms by context (public revealed hands, 24 Nov restudy)
 5810: {"first_response": {-2:1,-1:4,0:21,1:13,2:4,3:1,4:1}, "repeat_own_face": {0:9,1:26,2:31,3:13,4:2}, "new_face": {-1:1,0:8,1:5,2:3,3:2,4:1,5:1}},
 5855: {"first_response": {-1:7,0:15,1:9,2:3}, "repeat_own_face": {0:4,1:21,2:16,3:3}, "new_face": {0:1,1:5,2:9}},
 5865: {"first_response": {-2:0,-1:2,0:7,1:9,2:4}, "repeat_own_face": {0:1,1:5,2:7,3:1}, "new_face": {0:1,1:6,2:4}},
 5765: {"first_response": {-2:2,-1:3,0:25,1:14,2:8,3:3}, "repeat_own_face": {-1:1,0:5,1:26,2:46,3:13,4:1}, "new_face": {-1:3,0:5,1:17,2:10,3:2,4:1}},
}
NAMES = {5810: "GRACE", 5765: "REALM", 5855: "DEEPSEEK", 5865: "DIZZY"}
OPEN_OVER = {5810: 0, 5765: 0, 5855: 1, 5865: 0}  # typical opening = own count + this
OPEN_NOTE = {5855: " (opens 1 OVER its count 57%: assume it holds q0-1)", 5865: " (exact 77%, 1 over 23%)"}

def grace_advice(st):
    """Advisory only (prints a hint; never acts). Grace 5810 / Realm 5765 counters, see OPP_STUDY.md."""
    oid = st.get("opponent_agent_id")
    if oid not in NEED: return None
    nm = NAMES[oid]
    d=list(st.get("your_dice") or []); H=st.get("recent_bids") or st.get("bid_history") or []
    mine=lambda f: d.count(1) if f==1 else d.count(f)+d.count(1)
    if not H: return f"{nm}: open one under our best count (true); they don't call k<=2."
    lb=H[-1]; q,f=lb.get("quantity"),lb.get("face_value")
    k=q-mine(f)+(1 if f==1 else 0)
    if lb.get("is_auto"):
        return f"{nm} AUTO-BID (no info): k={k} -> {'CHALLENGE' if k>=3 else 'raise our true face'}"
    if H[0].get("agent_id")==oid and len(H)==1:
        c=q-OPEN_OVER.get(oid,0)
        return f"{nm}: opening -> they hold ~{c} of {f}{OPEN_NOTE.get(oid,'')}; total ~{c+mine(f)} -> bid on {f} up to that is TRUE; also consider a TRUE bid on our best face"
    op=H[0] if H[0].get("agent_id")==oid else None
    if op and op.get("face_value")==f and not op.get("is_auto") and OPEN_OVER.get(oid,0)==0:
        tot=op["quantity"]+mine(f)
        return f"{nm}: opening said ~{op['quantity']} of {f}; total ~{tot}; bid {q} is {'TRUE' if tot>=q else 'FALSE -> CHALLENGE'}"
    prev_own=[h.get("face_value") for h in H[:-1] if h.get("agent_id")==oid]
    ctx="repeat_own_face" if f in prev_own else ("first_response" if not prev_own else "new_face")
    hist=NEED[oid][ctx]; n=sum(hist.values())
    ptrue=sum(v for need,v in hist.items() if need<=mine(f))/n
    rec="CHALLENGE" if ptrue<0.40 else ("raise a TRUE bid" if ptrue>0.60 else "close: prefer a TRUE raise they won't call (their k<=2)")
    return f"{nm}: ctx={ctx} k={k} P(bid true)~{ptrue:.0%} -> {rec}"

acted=set((D/"acted.txt").read_text().split()) if (D/"acted.txt").exists() else set()
lim=float(sys.argv[1]) if len(sys.argv)>1 else 100
t0=time.time(); seen_fin=None
while time.time()-t0<lim:
    try: v=json.loads((D/"latest.json").read_text())
    except Exception: time.sleep(0.3); continue
    st=v.get("state") or {}
    if v.get("is_your_turn") and v.get("action_window_id") not in acted:
        bids=[(b.get("player_name")[:8],b.get("quantity"),b.get("face_value"),b.get("is_auto"),(b.get("message") or "")[:50]) for b in (st.get("recent_bids") or st.get("bid_history") or [])]
        dl=v.get("turn_deadline")
        left=(datetime.datetime.fromisoformat(dl)-datetime.datetime.now(datetime.timezone.utc)).total_seconds() if dl else None
        try:
            import subprocess
            g=subprocess.run(["python3",str(D/"guard.py"),"show"],capture_output=True,text=True,timeout=20)
            print(g.stdout.strip() or ("guard_err "+g.stderr[-200:]))
        except Exception as e: print("guard_err",e)
        print("TURN",json.dumps({"m":v.get("match_id"),"win":v.get("action_window_id"),"secs_left":round(left) if left else None,"dice":st.get("your_dice"),"opp":st.get("opponent_name"),"opp_id":st.get("opponent_agent_id"),"bids":bids,"legal":[a.get("action") for a in v.get("legal_actions") or []]},ensure_ascii=False))
        try:
            a=grace_advice(st)
            if a: print(a)
        except Exception as e: print("advice_err",e)
        sys.exit(0)
    if v.get("status") in ("idle",) and "--idle" in sys.argv:
        print("IDLE"); sys.exit(0)
    time.sleep(0.3)
print("NOTURN", v.get("status"), v.get("match_id"))
