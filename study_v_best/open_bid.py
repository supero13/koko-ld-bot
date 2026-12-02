"""Varied, count-grounded opening bids. Used only when the history is empty.

Mostly mine(B) or mine(B)-1 on a face we actually hold. A small random share is a
low 1-2 bluff. Quantity and face both vary so an opening of '3 of X' is no longer a tell.
Never bids face 1. Everything after the opening is left to the main policy.
"""
import random
from ldcore import cnt, best_face

BLUFF_P = 0.15

def open_action(d, rng=None):
    rng = rng or random
    d = list(d)
    mine = {f: cnt(d, f) for f in range(2, 7)}
    B = best_face(d)
    held = [f for f in range(2, 7) if d.count(f) > 0] or [f for f in range(2, 7) if mine[f] > 0] or [B]
    if rng.random() < BLUFF_P:
        q = 1 if rng.random() < 0.55 else 2
        zeros = [f for f in range(2, 7) if mine[f] == 0]
        if q == 1 and zeros and rng.random() < 0.45:
            f = rng.choice(zeros)
        else:
            f = min(held, key=lambda x: (mine[x], -x))
        return ('b', int(q), int(f))
    tied = [f for f in range(2, 7) if mine[f] == mine[B] and d.count(f) > 0] or [B]
    if rng.random() < 0.65:
        f = B if rng.random() < 0.55 else rng.choice(tied)
    else:
        f = rng.choice(held)
    m = max(1, mine[f])
    if m == 1:
        q = 1 if rng.random() < 0.8 else 2
    else:
        q = m if rng.random() < 0.5 else m - 1
    return ('b', int(max(1, q)), int(f))
