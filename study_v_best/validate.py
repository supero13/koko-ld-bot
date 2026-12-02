import json, collections
from multiprocessing import Pool
from run import match
from models import M
G = json.load(open('data/games.json'))
VER = {'FTcounter-33219': ('ft',), 'Pirate+-31069': ('pirate31069',), 'Pirate-32770': ('pirate29251',), 'STRICT-33253': ('strict',),
       'KOKO_IRONCLAD_V6-33343': ('kokov6',), 'v14': ('v14',), 'FTcounter-33149': ('ft',)}
def main():
    rows = []; pool = Pool(8)
    for v, hs in VER.items():
        g = [x for x in G if x['ver'] == v and x['reason'] == 'challenge']
        byo = collections.defaultdict(list)
        for x in g: byo[x['opp']].append(x['win'])
        tw = ts = tn = 0
        for o, ws in sorted(byo.items(), key=lambda t: -len(t[1])):
            mid = str(o) if str(o) in M and M[str(o)]['n'] >= 20 else 'pool'
            W, N = match(hs, ('model', mid), oid=o, hid=g[0]['me'], n=1600, seed=o, pool=pool)
            tw += sum(ws); ts += W / N * len(ws); tn += len(ws)
            if len(ws) >= 12: rows.append(f'  {v:24s} vs {M.get(str(o),{}).get("name",o)[:16]:16s} n={len(ws):3d} actual {100*sum(ws)/len(ws):5.1f}%  sim {100*W/N:5.1f}%')
        rows.append(f'{v:26s} ALL n={tn} actual {100*tw/tn:.1f}%  sim(same opponents, model) {100*ts/tn:.1f}%')
        print(rows[-1], flush=True)
    open('VALIDATION.txt', 'w').write('\n'.join(rows)); print('\n'.join(rows))
if __name__ == '__main__': main()
