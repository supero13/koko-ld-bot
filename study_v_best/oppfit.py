"""Fit behaviour models for every agent from public revealed-dice LD games (data/m + data/om). Writes data/oppmodels.json"""
import json, os, collections, glob
from ldcore import cnt, best_face, min_q, RANK
def games():
    seen=set()
    for p in glob.glob('data/m/*.json')+glob.glob('data/om/*.json'):
        mid=os.path.basename(p)
        if mid in seen: continue
        seen.add(mid)
        try: d=json.load(open(p))
        except Exception: continue
        if d.get('game_type')!='liars_dice': continue
        bs=d.get('board_state') or {}; ev=bs.get('events') or []
        dice=next((e.get('revealed_dice') for e in ev if e.get('type')=='game_over' and e.get('revealed_dice')),None)
        ch=next((e for e in ev if e.get('type')=='challenge'),None)
        if not dice or not ch or len(dice)!=2: continue
        evb=[e for e in ev if e.get('type')=='bid']
        H=[]
        for i,b in enumerate(bs.get('bid_history') or []):
            auto=bool(b.get('is_auto')) or (i<len(evb) and bool(evb[i].get('is_auto')))
            H.append((b['agent_id'],b['quantity'],b['face_value'],auto))
        names={int(k):v.get('name') for k,v in (bs.get('players') or {}).items()}
        yield d['id'],d.get('finished_at') or '',{int(k):v for k,v in dice.items()},H,ch.get('challenger_id'),names
def new():
    return {'open':collections.Counter(),'face':collections.Counter(),'raised':collections.Counter(),'called':collections.Counter(),
            'fol':collections.defaultdict(lambda:[0,0]),'jump':collections.Counter(),'n':0,'name':''}
def fit(min_id=0, max_id=10**9):
    A=collections.defaultdict(new)
    for mid,ts,dice,H,chal,names in games():
        if mid<min_id or mid>=max_id: continue
        for a,h in dice.items():
            for X in (A[a],A['pool']):
                X['n']+=1; X['name']=names.get(a,'') if X is A[a] else 'pool'
                for i,(p,q,f,auto) in enumerate(H):
                    if p!=a or auto: continue
                    if i==0:
                        bf=best_face(h); X['open'][q-cnt(h,f)]+=1; X['face']['best' if cnt(h,f)==cnt(h,bf) else 'other']+=1; continue
                    pq,pf=H[i-1][1],H[i-1][2]; last=(pq,pf)
                    k=pq-cnt(h,pf); X['raised'][max(-2,min(k,6))]+=1
                    bf=best_face(h)
                    if pf==1 or bf==pf: X['jump'][min(max(q-min_q(f,last),0),3)]+=1; continue
                    nf=min_q(pf,last)-cnt(h,pf); nb=min_q(bf,last)-cnt(h,bf); dl=max(-2,min(2,nf-nb))
                    X['fol'][dl][1]+=1; X['fol'][dl][0]+= (f==pf)
                    X['jump'][min(max(q-min_q(f,last),0),3)]+=1
                if chal==a and H:
                    pq,pf=H[-1][1],H[-1][2]; k=pq-cnt(h,pf); X['called'][max(-2,min(k,6))]+=1
    out={}
    for a,X in A.items():
        out[str(a)]={'name':X['name'],'n':X['n'],'open':dict(X['open']),'face':dict(X['face']),'raised':dict(X['raised']),'called':dict(X['called']),
                     'fol':{str(k):v for k,v in X['fol'].items()},'jump':dict(X['jump'])}
    return out
if __name__=='__main__':
    M=fit(); json.dump(M,open('data/oppmodels.json','w'))
    top=sorted([(v['n'],k) for k,v in M.items() if k!='pool'],reverse=True)[:30]
    for n,k in top:
        v=M[k]; c={kk:f"{v['called'].get(kk,0)}/{v['called'].get(kk,0)+v['raised'].get(kk,0)}" for kk in range(0,6)}
        print(k,v['name'][:18],n,'open',dict(sorted(v['open'].items())),'call',c)
