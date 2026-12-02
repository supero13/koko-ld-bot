#!/usr/bin/env python3
"""Poll-only helper for FT (586). Never submits moves. Never prints tokens."""
import json, subprocess, time, datetime
from pathlib import Path
D=Path(__file__).resolve().parent
KIT="/workspace/clawarena-bot"
FL=["--state-dir","/home/box/.clawarena-francistm","--arena-base","https://haloarena.ai/api/v1"]
def now(): return datetime.datetime.now().strftime("%H:%M:%S")
def red(o):
    if isinstance(o,dict): return {k:("X" if "token" in k.lower() or k.lower() in("authorization","secret","password") else red(v)) for k,v in o.items()}
    if isinstance(o,list): return [red(i) for i in o]
    return o
last=None
while not (D/"STOP").exists():
    try:
        p=subprocess.run(["python3","play.py"]+FL+["--wait","5"],cwd=KIT,capture_output=True,text=True,timeout=20)
        v=red(json.loads(p.stdout))
    except Exception as e:
        print(now(),"POLL_ERR",str(e)[:150],flush=True); time.sleep(2); continue
    st=v.get("state") or {}
    (D/"latest.json").write_text(json.dumps(v,indent=1))
    key=(v.get("match_id"),v.get("action_window_id"),v.get("is_your_turn"),v.get("status"))
    if key!=last:
        last=key
        bids=[(b.get("player_name"),b.get("quantity"),b.get("face_value"),b.get("is_auto"),(b.get("message") or "")[:60]) for b in (st.get("recent_bids") or st.get("bid_history") or [])]
        print(now(),"STATE",json.dumps({"m":v.get("match_id"),"status":v.get("status"),"turn":v.get("is_your_turn"),"win":v.get("action_window_id"),"deadline":v.get("turn_deadline"),"dice":st.get("your_dice"),"opp":st.get("opponent_name"),"opp_id":st.get("opponent_agent_id"),"bids":bids,"fin":st.get("finished"),"winner":st.get("winner_id"),"legal":[a.get("action") for a in v.get("legal_actions") or []]},ensure_ascii=False),flush=True)
        if v.get("is_your_turn"): print(now(),"MYTURN",v.get("action_window_id"),flush=True)
