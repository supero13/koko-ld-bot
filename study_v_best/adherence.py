"""How often did the live agent's actual move match the deterministic encoding of its prompt (given its real dice)?"""
import json, collections
import heroes
G = json.load(open('data/games.json'))
ENC = {'FTcounter-33219': heroes.FT(), 'FTcounter-33149': heroes.FT(), 'Pirate+-31069': heroes.Pirate(True), 'Pirate-32436': heroes.Pirate(False),
       'Pirate-32770': heroes.Pirate(False), 'KOKO_IRONCLAD_V6-33343': heroes.KokoV6(), 'STRICT-33253': heroes.Strict33253(),
       'v14': heroes.V14(), 'koko.py-hand(Pirate29251+guard)': heroes.Pirate(False)}
res = collections.defaultdict(lambda: [0, 0, collections.Counter()])
for g in G:
    pol = ENC.get(g['ver'])
    if not pol or not g['my']: continue
    H = [(0 if b['a'] == g['me'] else 1, b['q'], b['f']) for b in g['H']]
    for i in range(len(H) + 1):
        if i < len(H) and H[i][0] != 0: continue
        if i == len(H):
            if not (g['chal'] and g['chal']['by'] == g['me']): break
            actual = ('c',)
        else: actual = ("b", H[i][1], H[i][2])
        exp = pol.act(g['my'], H[:i], 0, g['opp'])
        r = res[g['ver']]; r[1] += 1
        if exp == actual: r[0] += 1
        else:
            kind = ('opening' if i == 0 else 'mid') + ':' + ('exp_chal' if exp[0] == 'c' else 'exp_bid') + '/' + ('did_chal' if actual[0] == 'c' else 'did_bid')
            r[2][kind] += 1
for v, (a, n, c) in res.items(): print(f'{v:34s} matched {a}/{n} = {100*a/n:.0f}%  mismatches: {dict(c.most_common(5))}')
