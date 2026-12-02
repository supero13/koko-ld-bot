#!/usr/bin/env python3
"""Safety net: if a turn window is about to expire (<=30s) and no move was sent for it, submit the GUARD PICK via act.sh. Logs AUTO."""
import json, time, datetime, subprocess, sys
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D)); import guard
done = set()
while not (D / "STOP").exists():
    try:
        v = json.loads((D / "latest.json").read_text())
        w = v.get("action_window_id"); acted = set((D / "acted.txt").read_text().split()) if (D / "acted.txt").exists() else set()
        dl = v.get("turn_deadline")
        if v.get("is_your_turn") and w and w not in acted and w not in done and dl:
            left = (datetime.datetime.fromisoformat(dl) - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
            if left <= 30:
                st = dict(v.get("state") or {}); st.setdefault("my_agent_id", 586)
                a = guard.analyze(st); r = a["rec"]
                if r is None or r[0] == "challenge": mv = {"action": "challenge"}
                else: mv = {"action": "bid", "params": {"quantity": r[1]["q"], "face": r[1]["f"]}}
                if mv["action"] == "challenge" and "challenge" not in [x.get("action") for x in v.get("legal_actions") or []]:
                    mv = {"action": "bid", "params": {"quantity": 1, "face": max(range(2, 7), key=lambda f: a["mine"][f])}}
                p = subprocess.run([str(D / "act.sh"), json.dumps(mv)], capture_output=True, text=True, timeout=40)
                done.add(w)
                with open(D / "acts.log", "a") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} AUTO window={w} left={left:.0f}s move={json.dumps(mv)} out={p.stdout.strip()[-120:]!r}\n")
    except Exception as e:
        with open(D / "safety.err", "a") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {e}\n")
    time.sleep(1)
