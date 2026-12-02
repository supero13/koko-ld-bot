"""Liar's Dice core: 2 players x 5 dice, one hand, first challenge ends it. 1s wild for 2-6; bid on 1s counts only 1s.
Order 2<3<4<5<6<1. A bid is (q,f). hist = list of (player, q, f)."""
import itertools, random
import numpy as np
RANK = {2: 0, 3: 1, 4: 2, 5: 3, 6: 4, 1: 5}
FACES = [2, 3, 4, 5, 6, 1]
TOTAL = 10
def cnt(d, f): return d.count(1) if f == 1 else d.count(f) + d.count(1)
def beats(b, last): return last is None or b[0] > last[0] or (b[0] == last[0] and RANK[b[1]] > RANK[last[1]])
def min_q(f, last):
    if last is None: return 1
    return last[0] if RANK[f] > RANK[last[1]] else last[0] + 1
def best_face(d): return max(range(2, 7), key=lambda x: (cnt(d, x), x))
HANDS = np.array(list(itertools.product(range(1, 7), repeat=5)), dtype=np.int8)
# CNT[h, f] count incl wild (f index by face value 1..6; col 0 unused)
CNT = np.zeros((len(HANDS), 7), dtype=np.int8)
for f in range(1, 7):
    CNT[:, f] = (HANDS == f).sum(1) + (0 if f == 1 else (HANDS == 1).sum(1))
def play(pa, pb, rng, start=0, dice=None, log=False):
    """pa,pb: objects with .act(dice, hist, me) -> ('c',) or ('b',q,f). Returns winner index (0/1) and hist."""
    d = dice or [[rng.randint(1, 6) for _ in range(5)] for _ in range(2)]
    P = [pa, pb]; hist = []; t = start
    for _ in range(40):
        last = (hist[-1][1], hist[-1][2]) if hist else None
        a = P[t].act(d[t], hist, t)
        if a[0] == 'b':
            b = (int(a[1]), int(a[2]))
            if b[0] > TOTAL or not beats(b, last) or not (1 <= b[1] <= 6):
                a = ('c',) if last else ('b', 1, best_face(d[t]))
                if a[0] == 'b': b = (1, a[2])
        if a[0] == 'c':
            if not last: a = ('b', 1, best_face(d[t])); b = (1, a[2])
            else:
                tot = cnt(d[0], last[1]) + cnt(d[1], last[1])
                bidder = hist[-1][0]
                true = tot >= last[0]
                return (bidder if true else t), hist, d
        hist.append((t, b[0], b[1])); t = 1 - t
    return 1 - t, hist, d
