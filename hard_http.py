"""Wall-clock deadline for HaloArena HTTP calls.

urllib's timeout is a per-socket-read idle timeout, so a slow-drip or a
long-poll that keeps the socket alive can hang for minutes. Every call is
instead run in a daemon thread and abandoned after HARD_S seconds; the
urllib opener is then rebuilt so the next call uses a fresh connection.
"""
from __future__ import annotations
import threading, time, urllib.request

HARD_S = 8.0
WATCHDOG_S = 15.0

def run_with_deadline(fn, seconds, *args, on_timeout=None, **kwargs):
    """Run fn(*args, **kwargs); if it has not returned in `seconds`, call
    on_timeout (if any) and raise TimeoutError. The worker is a daemon thread
    and may outlive this call; its result is ignored after the deadline."""
    seconds = float(seconds)
    box = {}
    done = threading.Event()
    def work():
        try:
            box["r"] = fn(*args, **kwargs)
        except Exception as e:
            box["e"] = e
        finally:
            done.set()
    t = threading.Thread(target=work, daemon=True, name="hard-http")
    t.start()
    if not done.wait(seconds):
        if on_timeout:
            try:
                on_timeout()
            except Exception:
                pass
        raise TimeoutError(f"hard deadline {seconds:.0f}s exceeded")
    if "e" in box:
        raise box["e"]
    return box["r"]

def rebuild(arena_client, reason=""):
    old = getattr(arena_client, "_API_OPENER", None)
    arena_client._API_OPENER = urllib.request.build_opener(arena_client._NoAPIRedirect())
    if old is not None and old is not arena_client._API_OPENER:
        try:
            old.close()
        except Exception:
            pass
    return reason

def install(arena_client, log=None, hard_s=HARD_S):
    """Monkey-patch arena_client.request so every kit HTTP call has a hard
    wall-clock cap of hard_s seconds and rebuilds the opener after a timeout."""
    orig_request = arena_client.request
    hard_s = float(hard_s)

    def _rebuild():
        reason = f"hard deadline {hard_s:.0f}s"
        rebuild(arena_client, reason)
        if log:
            try:
                log("moves.log", f"REBUILD_CLIENT {reason}")
            except Exception:
                pass

    def request(method, path, *, token=None, payload=None, timeout=70):
        wall = min(float(timeout if timeout is not None else hard_s), hard_s)
        try:
            return run_with_deadline(
                orig_request, wall, method, path,
                on_timeout=_rebuild, token=token, payload=payload, timeout=wall,
            )
        except TimeoutError as e:
            return 0, {"status": "error", "message": f"network error: {e}"}

    arena_client.request = request
    arena_client.rebuild_client = lambda reason="": rebuild(arena_client, reason)
    return request
