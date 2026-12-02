"""Big Josh (agent 5810, earlier names 'Stability 🎲', 'Grace ❤️') counter for Koko's Bayes2 brain.
Same Bayes2 search; only the opponent model changes when the opponent is Big Josh: call/raise/open/jump rates fitted
on his games since the rename (id >= 265566), with his games vs Koko as the specific layer (he calls Koko's 1-2-die
raises far more often than anyone else's). Every other opponent: identical to the stock Bayes2 (same object path)."""
import sys, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'study_v_best'))
import models
from bayes import Bayes2
BJ_ID = 5810
BJ_NAMES = ('big josh', 'stability')
for _t in ('table_bj', 'table_bj_allopp', 'table_bj_grace', 'table_bj_early', 'table_bj_late', 'table_bj_earlyall'):
    _p = f'{HERE}/{_t}.json'
    if os.path.exists(_p) and _t not in models.TABLES: models.TABLES[_t] = json.load(open(_p))
def is_bj(opp=None, name=None):
    try:
        if opp is not None: return int(opp) == BJ_ID   # id wins when known; name only as a fallback
    except Exception: pass
    n = (name or '').lower()
    return any(x in n for x in BJ_NAMES)
class CounterBayes2(Bayes2):
    def __init__(s, bj_table='table_bj', **kw):
        super().__init__(**kw); s.bj_table = bj_table; s._bj = None
        s.name = f'Bayes2+BJ({bj_table})'
    def model(s, opp):
        if opp is not None and is_bj(opp):
            if s._bj is None: s._bj = models.Model(str(BJ_ID), table=s.bj_table)
            return s._bj
        return super().model(opp)
