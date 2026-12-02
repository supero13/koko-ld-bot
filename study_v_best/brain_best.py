"""Drop-in replacement for the hand loop's brain.py (same API). decide = BEST-code (Bayes2) -> legality check;
any error/illegal move falls back to the loop's own brain.decide (Pirate 29251 + guard). Not wired in anywhere."""
import time, brain as _base
import best_decide
norm, is_legal, guard_pick, trivial = _base.norm, _base.is_legal, _base.guard_pick, _base.trivial
ME = _base.ME
def decide(st, legal):
    t0 = time.monotonic(); st = norm(st)
    try:
        move, info = best_decide.decide(st, legal, me=ME)
        if is_legal(move, st, legal):
            info["decide_ms"] = round((time.monotonic() - t0) * 1000); return move, info
        info0 = {"best_illegal": move}
    except Exception as e:
        info0 = {"best_err": repr(e)[:120]}
    move, info = _base.decide(st, legal); info.update(info0); info["source"] = "fallback:" + str(info.get("source")); return move, info
