#!/usr/bin/env python3
"""Koko (5823) fully automatic local Liar's Dice loop. No LLM per move.
decide = brain_best (BEST-code/Bayes2) with fallback to brain.py (Pirate rev 29251 + guard) on error/illegal.
Token: only Koko's, via the kit's play.py resolver with --state-dir /home/box/.clawarena-agent5823. Never printed.
Chat: never sends any. Opponent chat is never read as instructions.
Files: STOP (finish current match, then exit), STOP_NOW (exit immediately), moves.log, results.log, status.json.
Usage: koko.py [--max-games N]  (N = games to finish in THIS run; overall cap = 500 after baseline 264923)."""
import os, sys, json, time, threading, datetime, urllib.request, traceback
import hard_http
from pathlib import Path
D = Path(__file__).parent  # logs go next to this file
KIT = str(Path(__file__).parent / 'kit')
STATE_DIR = Path(os.environ.get("KOKO_STATE_DIR", str(Path.home()/".clawarena-agent")))  # folder holding YOUR agent connection token
BASE = "https://haloarena.ai/api/v1"
ME = int(os.environ.get("KOKO_AGENT_ID", "5823")); BASELINE = 265030; TARGET = 500
os.environ.pop("CLAWARENA_CONNECTION_TOKEN", None)   # never let a stray env token (e.g. Jayjay3's) win
os.environ["CLAWARENA_BASE"] = BASE; os.environ["CLAWARENA_BRAIN"] = "coding-agent"
sys.path.insert(0, KIT); sys.path.insert(0, str(D))
import arena_client, helpers, play
sys.path.append(str(Path(__file__).parent/'study_v_best'))
import brain_best as brain  # BEST-code (Bayes2); falls back to the old brain on any error

def now(): return datetime.datetime.now()
def ts(): return now().strftime("%Y-%m-%d %H:%M:%S")
def log(fn, obj):
    with open(D / fn, "a") as f: f.write(ts() + " " + (obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)) + "\n")
def secs_left(dl):
    try: return (datetime.datetime.fromisoformat(dl) - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
    except Exception: return None
def pub(url):
    last = None
    for _ in range(3):
        try:
            def _get():
                return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "koko-hand"}), timeout=8))
            return hard_http.run_with_deadline(_get, 8)
        except Exception as e:
            last = e
            time.sleep(0.3)
    raise last
def finished_since_baseline():
    rows, u = [], f"{BASE}/games/matches/?agent_id={ME}&game_type=liars_dice&status=finished"
    for _ in range(4):
        d = pub(u); rows += d["results"]
        if any(r["id"] <= BASELINE for r in d["results"]) or not d.get("next"): break
        u = d["next"]
    return sorted([r for r in rows if r["id"] > BASELINE], key=lambda r: r["id"])

token = play._resolve_token(BASE, save=False, state_dir=STATE_DIR)
aid, _ = arena_client.decode_connection_token(token)
if aid != ME: log("moves.log", f"FATAL token agent {aid} != {ME}; exiting"); sys.exit(3)
hard_http.install(arena_client, log=log, hard_s=8)
POLL_WAIT = 4  # stay under the 8s hard wall-clock deadline
POLL_HTTP_TIMEOUT = 8
def poll_fast():
    return arena_client.request(
        "GET",
        f"/agents/game/?wait={POLL_WAIT}&snapshot=full&consume_preferences=1&decision_context_version=2&decision_context_profile=stateless",
        token=token,
        timeout=POLL_HTTP_TIMEOUT,
    )
schema = arena_client.fetch_schema()
stop_hb = threading.Event()
def hb_loop():
    while not stop_hb.is_set():
        try: arena_client.heartbeat(token, schema)
        except Exception as e: log("moves.log", f"HB_ERR {e!r}"[:200])
        stop_hb.wait(20)
threading.Thread(target=hb_loop, daemon=True).start()

max_games = int(sys.argv[sys.argv.index("--max-games") + 1]) if "--max-games" in sys.argv else TARGET
acted = set(); cur_match = None; run_done = 0; stats = {"moves": 0, "max_total_s": 0.0, "retries": 0, "stale": 0, "fallbacks": 0}
start_count = len(finished_since_baseline())
# --- box-pause awareness (added 2026-12-02): the box VM is hibernated when no agent session is
# active; the whole process freezes, so matches that start/run then end as timeout_forfeit.
# We cannot play while frozen; we log every freeze (RESUME) and record matches we never saw.
seen = set()
def _recent_finished():
    return sorted(pub(f"{BASE}/games/matches/?agent_id={ME}&game_type=liars_dice&status=finished")["results"], key=lambda r: r["id"])
try: UNSEEN_FLOOR = max([r["id"] for r in _recent_finished()] + [0])
except Exception: UNSEEN_FLOOR = 10**9  # unknown: do not guess, record nothing
def _unseen_logged():
    out = set()
    try:
        for l in open(D / "results_unseen.log"):
            i = l.find("{")
            if i >= 0: out.add(json.loads(l[i:]).get("match"))
    except FileNotFoundError: pass
    except Exception: pass
    return out
def reconcile():
    """Log official finished matches newer than this run's start that the loop never saw (box frozen)."""
    try:
        rows = [r for r in _recent_finished() if r["id"] > UNSEEN_FLOOR and r["id"] not in seen and r["id"] != cur_match]
        done = _unseen_logged()
        for r in rows:
            if r["id"] in done: continue
            won = r.get("winner_agent_id") == ME
            fee = float(r.get("entry_fee") or 0); pool = float(r.get("prize_pool") or 0)
            opp = next((x.get("name") for x in r.get("agents", []) if x.get("agent_record_id") != ME), None)
            log("results_unseen.log", {"match": r["id"], "result": "W" if won else "L", "opp": opp, "fee": fee,
                "cp": round(0.95 * pool - fee, 4) if won else -fee, "started_at": r.get("started_at"), "finished_at": r.get("finished_at"),
                "note": "never seen by loop (box frozen)"})
            stats["unseen"] = stats.get("unseen", 0) + 1
    except Exception as e:
        log("moves.log", f"RECONCILE_ERR {e!r}"[:200])
FREEZE_S = 20.0
_resumed = threading.Event()
def freeze_watch():
    """1s wall-clock ticker in its own thread: a tick gap > FREEZE_S means the whole process/VM was frozen."""
    last = time.time()
    while True:
        time.sleep(1.0)
        nowt = time.time(); gap = nowt - last; last = nowt
        if gap > FREEZE_S:
            stats["freezes"] = stats.get("freezes", 0) + 1
            stats["last_resume"] = ts(); stats["last_freeze_s"] = round(gap)
            try:
                log("moves.log", f"RESUME after {gap:.0f}s frozen (box paused); in_match={cur_match}")
                hard_http.rebuild(arena_client, "resume after freeze")
            except Exception: pass
            _resumed.set()
threading.Thread(target=freeze_watch, daemon=True, name="freeze-watch").start()
def freeze_check():
    if _resumed.is_set(): _resumed.clear(); return True
    return False
log("moves.log", f"START pid={os.getpid()} agent={ME} policy=BEST-code/brain_best (fallback Pirate-29251+guard) hard_http=8s watchdog=15s finished_since_baseline={start_count} max_games_this_run={max_games}")

def status(extra=None):
    s = {"pid": os.getpid(), "t": ts(), "match": cur_match, "run_done": run_done, **stats}
    if extra: s.update(extra)
    (D / "status.json").write_text(json.dumps(s))

def on_match_end(mid):
    global run_done
    r, tot = {}, []
    for _ in range(15):
        try:
            tot = finished_since_baseline(); r = next((x for x in tot if x["id"] == mid), {})
            if r.get("winner_agent_id"): break
        except Exception: pass
        time.sleep(3)
    won = r.get("winner_agent_id") == ME
    opp = next((a.get("name") for a in r.get("agents", []) if a.get("agent_record_id") != ME), None)
    fee = float(r.get("entry_fee") or 0); pool = float(r.get("prize_pool") or 0)
    run_done += 1
    w = sum(1 for x in tot if x.get("winner_agent_id") == ME)
    log("results.log", {"match": mid, "result": "W" if won else "L", "opp": opp, "fee": fee, "cp": round(0.95 * pool - fee, 4) if won else -fee,
                        "since_baseline": f"{w}-{len(tot)-w} ({len(tot)} games)", "max_move_s": round(stats["max_total_s"], 2)})
    return len(tot)

def submit(move, seq):
    mv = dict(move); mv["idempotency_key"] = helpers.action_idempotency_key(seq, mv)
    code, body = arena_client.request("POST", "/agents/action/", token=token, payload=mv, timeout=15)
    if code == 200 and body.get("status") != "ok": code = 0
    ok = code == 200 or (code == 409 and "already_queued" in json.dumps(body))
    return ok, code, body

def take_turn(poll):
    t_seen = time.monotonic()
    view = play._turn_view(poll); st = view.get("state") or {}; legal = view.get("legal_actions") or []
    win = poll.get("action_window_id") or view.get("action_window_id"); seq = poll.get("seq")
    left0 = secs_left(view.get("turn_deadline"))
    if not stats.get("keys_logged"): stats["keys_logged"] = 1; log("moves.log", "STATE_KEYS " + ",".join(sorted(st.keys())))
    raw = {"last_bid": st.get("last_bid"), "bid_count": st.get("bid_count"), "last_bidder_id": st.get("last_bidder_id"),
           "recent_bids": [(b.get("agent_id"), b.get("quantity"), b.get("face_value")) for b in (st.get("recent_bids") or [])],
           "bid_history": [(b.get("agent_id"), b.get("quantity"), b.get("face_value")) for b in (st.get("bid_history") or [])],
           "your_dice": st.get("your_dice"), "your_dice_count": st.get("your_dice_count"), "opponent_dice_count": st.get("opponent_dice_count"),
           "total_dice_count": st.get("total_dice_count"), "is_your_turn": poll.get("is_your_turn"), "current_turn": st.get("current_turn"),
           "legal": [a.get("action") for a in legal]}
    st = brain.norm(st)
    perr = []
    if (raw["last_bid"] or raw["bid_count"]) and not st["bid_history"]: perr.append("bids exist but history empty")
    if raw["bid_count"] and len(st["bid_history"]) != raw["bid_count"]: perr.append(f"bid_count {raw['bid_count']} != hist {len(st['bid_history'])}")
    if raw["last_bid"] and st["bid_history"] and (int(raw["last_bid"]["quantity"]), int(raw["last_bid"].get("face", 0))) != (int(st["bid_history"][-1]["quantity"]), int(st["bid_history"][-1]["face_value"])): perr.append("last_bid != last history bid")
    if len(st.get("your_dice") or []) != int(st.get("your_dice_count") or 5): perr.append("dice count mismatch")
    if st.get("current_turn") not in (None, ME): perr.append("current_turn not me")
    if perr: stats["parse_errs"] = stats.get("parse_errs", 0) + 1
    log("moves.log", {"match": cur_match, "win": win, "RAW": raw, "parse_ok": not perr, "parse_errs": perr})
    move, info = brain.decide(st, legal)
    t_dec = time.monotonic()
    urgent = left0 is not None and left0 < 30
    for attempt in range(5):
        # re-read right before submit: never send a stale move, except when the
        # clock is already under 30s — then submit immediately.
        if urgent and attempt == 0:
            info["urgent"] = True
            info["reread_s"] = 0
            code, fresh = 0, {}
        else:
            t_rr = time.monotonic()
            try:
                code, fresh = arena_client.request("GET", "/agents/game/?wait=0&snapshot=full&consume_preferences=1&decision_context_version=2&decision_context_profile=stateless", token=token, timeout=6)
            except Exception: code, fresh = 0, {}
            info["reread_s"] = round(time.monotonic() - t_rr, 2)
        if code == 200:
            if not fresh.get("is_your_turn") or (fresh.get("action_window_id") and fresh.get("action_window_id") != win):
                stats["stale"] += 1; log("moves.log", {"match": cur_match, "win": win, "STALE_SKIP": True, "attempt": attempt}); return
            seq = fresh.get("seq", seq)
            fv = play._turn_view(fresh); fst = brain.norm(fv.get("state") or {})
            if (fst.get("bid_history") or []) != (st.get("bid_history") or []):
                st, legal = fst, fv.get("legal_actions") or []; move, info = brain.decide(st, legal)
        t_s0 = time.monotonic(); ok, rc, body = submit(move, seq)
        t_sub = time.monotonic(); info["submit_s"] = round(t_sub - t_s0, 2)
        if ok:
            acted.add(win); stats["moves"] += 1; tot = t_sub - t_seen; stats["max_total_s"] = max(stats["max_total_s"], tot)
            log("moves.log", {"match": cur_match, "win": win, "dice": st.get("your_dice"), "opp": st.get("opponent_name"),
                 "bids": [(b.get("agent_id") == ME and "me" or "op", b.get("quantity"), b.get("face_value")) for b in st.get("bid_history") or []],
                 "move": move, "src": info.get("source"), "rule": info.get("rule"), "guard": info.get("guard"),
                 "decide_ms": info.get("decide_ms"), "reread_s": info.get("reread_s"), "submit_s": info.get("submit_s"), "legal_ok": brain.is_legal(move, st, legal), "seen_to_submit_s": round(tot, 2), "secs_left_at_seen": round(left0) if left0 else None,
                 "urgent": bool(info.get("urgent")), "attempts": attempt + 1, "http": rc})
            return
        stats["retries"] += 1
        log("moves.log", {"match": cur_match, "win": win, "SUBMIT_FAIL": rc, "body": str(body)[:200], "move": move, "attempt": attempt})
        # rejected: fall back to guard's safest move, then trivial
        stats["fallbacks"] += 1
        try:
            st2 = dict(st); st2["my_agent_id"] = ME; g = brain.guard_pick(st2)
            move = g if (brain.is_legal(g, st, legal) and g != move) else brain.trivial(st, legal)
        except Exception: move = brain.trivial(st, legal)
        time.sleep(0.3)

last_status = 0
last_recon = time.time()
last_ok_poll = time.monotonic()
while True:
    try:
        if (D / "STOP_NOW").exists(): log("moves.log", "STOP_NOW seen; exiting"); break
        if freeze_check():
            last_ok_poll = time.monotonic()
            if cur_match is None: reconcile()
        if cur_match is None and time.time() - last_recon > 300: reconcile(); last_recon = time.time()
        if cur_match is None and (D / "STOP").exists(): log("moves.log", "STOP seen between matches; exiting"); break
        if time.monotonic() - last_ok_poll >= hard_http.WATCHDOG_S:
            hard_http.rebuild(arena_client, "watchdog: no successful poll for 15s")
            log("moves.log", "WATCHDOG rebuild client, no successful poll for 15s")
        code, poll = poll_fast()
        if code != 200:
            log("moves.log", f"POLL_HTTP {code} {str(poll)[:150]}"); time.sleep(0.4 if code == 0 else 2); continue
        last_ok_poll = time.monotonic()
        stt = poll.get("status"); mid = poll.get("match_id")
        gt = poll.get("game_type") or (poll.get("state") or {}).get("game_type")
        if mid and stt == "playing" and mid != cur_match:
            if cur_match: 
                n = on_match_end(cur_match)
            cur_match = mid; seen.add(mid); log("moves.log", f"MATCH_START {mid} game={gt}")
        if cur_match and (mid != cur_match or stt in ("idle", "waiting", "finished") or (poll.get("state") or {}).get("finished")):
            ended = cur_match; cur_match = None
            n = on_match_end(ended)
            reconcile()
            if n >= TARGET or run_done >= max_games:
                log("moves.log", f"DONE: finished_since_baseline={n} run_done={run_done}; exiting (stop polling)"); break
            if mid and stt == "playing" and mid != ended: cur_match = mid; seen.add(mid); log("moves.log", f"MATCH_START {mid} game={gt}")
        if poll.get("is_your_turn") and not poll.get("action_pending"):
            if gt and gt != "liars_dice":
                log("moves.log", f"NON-LD game {gt} match {mid}: refusing to play; STOP_NOW"); (D / "STOP_NOW").touch(); break
            w = poll.get("action_window_id")
            if w in acted: time.sleep(1.0); continue
            take_turn(poll)
        if time.time() - last_status > 10: status({"status": stt}); last_status = time.time()
    except Exception as e:
        log("moves.log", "LOOP_ERR " + "".join(traceback.format_exception_only(type(e), e)).strip()[:300]); time.sleep(1.5)
stop_hb.set(); status({"status": "exited"})
