"""Record (features -> action) of a hero across simulated games vs the opponent mix; print a decision table."""
import random, json, sys, collections
from multiprocessing import Pool
from ldcore import cnt, RANK, TOTAL, min_q, best_face, play
from run import build, Bound
from suite import SET
def feats(d, hist, me):
    B = best_face(d); mB = cnt(d, B); last = (hist[-1][1], hist[-1][2]) if hist else None
    if not last:
        return ('open', mB)
    q, F = last; mF = cnt(d, F); k = q - mF + (F == 1); R = q if RANK[B] > RANK[F] else q + 1; kR = R - mB
    nF = sum(1 for h in hist if h[0] != me and h[2] == F)
    return ('resp', 'O' if len(hist) == 1 else 'L', min(k, 5), max(-2, min(kR, 5)), min(mF, 3), min(mB, 4), min(nF, 2), F == B)
def kind(a, d, hist):
    if a[0] == 'c': return 'CH'
    B = best_face(d); last = (hist[-1][1], hist[-1][2]) if hist else None
    q, f = a[1], a[2]; mq = min_q(f, last)
    if not last: return f"open {q - cnt(d, f):+d} {'B' if cnt(d, f) == cnt(d, B) else 'x'}"
    tag = 'F' if f == last[1] else ('B' if cnt(d, f) == cnt(d, B) else 'X')
    return f'{tag}+{q - mq}'
def worker(x):
    hs, n, seed = x; rng = random.Random(seed); H = build(hs); out = collections.defaultdict(collections.Counter)
    class Rec:
        def act(s2, d, hist, me):
            a = H.act(d, hist, me, s2.opp)
            out[str(feats(d, hist, me))][kind(a, d, hist)] += 1
            return a
    tw = sum(w for _, w in SET)
    for i in range(n):
        o = rng.choices([o for o, _ in SET], [w for _, w in SET])[0]
        O = build(('model', str(o))); R = Rec(); R.opp = o
        play(R, Bound(O, 586, rng), rng, start=i % 2)
    return {k: dict(v) for k, v in out.items()}
if __name__ == '__main__':
    hs = json.loads(sys.argv[1]); n = int(sys.argv[2])
    with Pool(6) as p: parts = p.map(worker, [(tuple(hs) if isinstance(hs, list) else hs, n // 6, s) for s in range(6)])
    T = collections.defaultdict(collections.Counter)
    for part in parts:
        for k, v in part.items(): T[k].update(v)
    json.dump({k: dict(v) for k, v in T.items()}, open(sys.argv[3], 'w'))
