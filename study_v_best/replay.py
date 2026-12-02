"""Replay real recent losses (and wins) of ZUGBO/FT and Koko: at every decision we made, what would BEST-code have done?
Outcome is only certain when BEST would have challenged a bid we raised over (truth known from revealed dice) or
the final move is identical."""
import json, collections, sys
from bayes import Bayes2
from ldcore import cnt
G = json.load(open('data/games.json'))
import rules
RB = json.load(open('data/rules3_best.json'))
CANDS = {'BEST-code': Bayes2(gamma=0.45, per_opp=True, table='train'),
         'BEST-prompt': rules.Rules3(**dict(RB, safe_ids=[5862, 1644, 5794]))}
H2 = None
def run(sel, label):
    stat = collections.Counter(); ex = []
    for g in sel:
        H = [(0 if b['a'] == g['me'] else 1, b['q'], b['f']) for b in g['H']]
        decided = None
        for i in range(len(H) + 1):
            mine_turn = (i < len(H) and H[i][0] == 0) or (i == len(H) and g['chal'] and g['chal']['by'] == g['me'])
            if not mine_turn: continue
            actual = ('c',) if i == len(H) else ('b', H[i][1], H[i][2])
            best = H2.act(g['my'], H[:i], 0, g['opp'])
            if best != actual:
                if best[0] == 'c':
                    q, f = H[i - 1][1], H[i - 1][2]; true = cnt(g['my'], f) + cnt(g['od'], f) >= q
                    decided = 'BEST challenges earlier -> ' + ('LOSS anyway' if true else 'WIN')
                else:
                    if i < len(H): decided = 'BEST bids differently -> unknown'
                    else:
                        decided = 'BEST raises instead of our losing call -> unknown'
                break
        if decided is None: decided = 'same moves -> same result'
        stat[decided] += 1
        if 'WIN' in decided and len(ex) < 8: ex.append(g['id'])
    print(label, len(sel), dict(stat.most_common()), 'examples', ex)
    return stat
if __name__ == '__main__':
    out = {}
    for cn, pol in CANDS.items():
        H2 = pol; globals()['H2'] = pol
        tl = [g for g in G if 'hand(Pirate' in g['ver'] and g['my'] and g['od'] and g['reason'] == 'challenge' and g['ts'] >= '2026-11-30']
        out[cn + ' tonight hand-loop LOSSES'] = dict(run([g for g in tl if not g['win']], cn + ' tonight-hand LOSSES'))
        out[cn + ' tonight hand-loop WINS'] = dict(run([g for g in tl if g['win']], cn + ' tonight-hand WINS'))
        rec = [g for g in G if g['me'] in (586, 5823) and g['my'] and g['od'] and g['reason'] == 'challenge' and g['id'] >= 255178]
        L = [g for g in rec if not g['win']][-200:]; W = [g for g in rec if g['win']][-200:]
        out[cn + ' recent LOSSES'] = dict(run(L, cn + ' recent LOSSES')); out[cn + ' recent WINS'] = dict(run(W, cn + ' recent WINS'))
    json.dump(out, open('data/replay.json', 'w'), indent=1)
if False:
    rec = [g for g in G if g['me'] in (586, 5823) and g['my'] and g['od'] and g['reason'] == 'challenge' and g['id'] >= 255178]
    L = [g for g in rec if not g['win']]; W = [g for g in rec if g['win']]
    run(L[-200:], 'recent real LOSSES'); run(W[-200:], 'recent real WINS (check we do not throw them)')
