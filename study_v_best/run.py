import random, sys, json, os
from multiprocessing import Pool
from ldcore import play
import heroes, models, bayes, rules
def build(spec):
    kind, *a = spec
    if kind == 'pirate29251': return heroes.Pirate(False)
    if kind == 'pirate31069': return heroes.Pirate(True)
    if kind == 'ft': return heroes.FT()
    if kind == 'v14': return heroes.V14()
    if kind == 'kokov6': return heroes.KokoV6()
    if kind == 'strict': return heroes.Strict33253()
    if kind == 'model': return models.Model(a[0], table=(a[1] if len(a) > 1 else None))
    if kind == 'bayes': return bayes.Bayes(**(a[0] if a else {}))
    if kind == 'bayes2': return bayes.Bayes2(**(a[0] if a else {}))
    if kind == 'rules': return rules.Rules(**(a[0] if a else {}))
    if kind == 'rules3': return rules.Rules3(**(a[0] if a else {}))
    if kind == 'rules2': return rules.Rules2(**(a[0] if a else {}))
    raise ValueError(kind)
class Bound:
    def __init__(s, p, opp, rng): s.p, s.opp, s.rng = p, opp, rng
    def act(s, d, hist, me):
        try: return s.p.act(d, hist, me, s.opp, rng=s.rng)
        except TypeError: return s.p.act(d, hist, me, s.opp)
def job(x):
    hs, os_, oid, hid, n, seed = x
    rng = random.Random(seed); H = build(hs); O = build(os_)
    w = 0
    for i in range(n):
        r, hist, d = play(Bound(H, oid, rng), Bound(O, hid, rng), rng, start=i % 2)
        w += (r == 0)
    return w, n
def match(hs, os_, oid=None, hid=586, n=2000, seed=1, chunks=8, pool=None):
    jobs = [(hs, os_, oid, hid, n // chunks, seed * 1000 + c) for c in range(chunks)]
    res = list((pool.map if pool else map)(job, jobs))
    W = sum(r[0] for r in res); N = sum(r[1] for r in res)
    return W, N
