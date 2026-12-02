import random, json, sys, collections
from multiprocessing import Pool
from ldcore import play
from run import build, Bound
from suite import SET
from distill import feats, kind
def worker(x):
    n, seed, other = x; rng = random.Random(seed); H = build(('bayes2', {'gamma': 0.45, 'per_opp': False})); F = build(other)
    out = collections.defaultdict(collections.Counter)
    class Rec:
        def act(s2, d, hist, me):
            ev = H.evaluate(d, hist, me, s2.opp); a = ev[0][1]
            b = F.act(d, hist, me, s2.opp)
            if a != b:
                va = ev[0][0]; vb = next((v for v, m, _ in ev if m == b), None)
                loss = (va - vb) if vb is not None else 0.3
                out[f"{feats(d, hist, me)[:2]} BEST={kind(a, d, hist)} OTHER={kind(b, d, hist)}"].update({'n': 1, 'loss': loss})
            else: out['agree'].update({'n': 1})
            return a
    for i in range(n):
        o = rng.choices([o for o, _ in SET], [w for _, w in SET])[0]
        O = build(('model', str(o))); R = Rec(); R.opp = o
        play(R, Bound(O, 586, rng), rng, start=i % 2)
    return {k: dict(v) for k, v in out.items()}
if __name__ == '__main__':
    other = tuple(json.loads(sys.argv[1])); n = int(sys.argv[2])
    with Pool(6) as p: parts = p.map(worker, [(n // 6, s, other) for s in range(6)])
    T = collections.defaultdict(collections.Counter)
    for part in parts:
        for k, v in part.items(): T[k].update(v)
    ag = T.pop('agree')['n']; tot = ag + sum(v['n'] for v in T.values())
    print('agree', ag, 'of', tot)
    for k, v in sorted(T.items(), key=lambda t: -t[1]['loss'])[:40]:
        print(f"{v['loss']:7.1f}  n={v['n']:4d}  {k}")
