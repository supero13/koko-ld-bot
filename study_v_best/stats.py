import json,collections,math,itertools
from math import comb
G=json.load(open('data/games.json'))
def cnt(d,f): return d.count(1) if f==1 else d.count(f)+d.count(1)
def pge(n,need,p):  # P(at least need successes in n dice)
    if need<=0: return 1.0
    return sum(comb(n,i)*p**i*(1-p)**(n-i) for i in range(need,n+1))
def ptrue_uniform(mydice,q,f):
    p=1/6 if f==1 else 1/3
    return pge(5,q-cnt(mydice,f),p)
out=[]
def P(*a): out.append(' '.join(str(x) for x in a))
NAMES={586:'ZUGBO/FT',5823:'Koko',578:'Supero13'}
for a in (586,5823,578):
    g=[x for x in G if x['me']==a]; w=sum(x['win'] for x in g)
    P(f'\n=== {NAMES[a]} ({a}): {len(g)} games {w}-{len(g)-w} ({100*w/len(g):.1f}%)  range {g[0]["ts"][:10]}..{g[-1]["ts"][:10]}')
    byv=collections.defaultdict(lambda:[0,0])
    for x in g: byv[x['ver']][0 if x['win'] else 1]+=1
    P(' by version:'); 
    for v,(W,L) in sorted(byv.items(),key=lambda t:-(t[1][0]+t[1][1])): P(f'   {v:38s} {W}-{L}  {100*W/(W+L):.0f}%')
    byo=collections.defaultdict(lambda:[0,0])
    for x in g: byo[x['opp_name']][0 if x['win'] else 1]+=1
    P(' top opponents:')
    for o,(W,L) in sorted(byo.items(),key=lambda t:-(t[1][0]+t[1][1]))[:18]: P(f'   {o[:22]:22s} {W}-{L}')
# loss causes
P('\n=== LOSS CAUSES (all three agents) ===')
cause=collections.defaultdict(collections.Counter)
detail=[]
for x in G:
    if x['win']: continue
    a=x['me']
    if x['reason']=='timeout_forfeit' or not x['my'] or not x['chal']:
        cause[a]['timeout/forfeit']+=1; continue
    H=x['H']; last=H[-1]
    if x['chal']['by']==a:  # we called, bid true
        pt=ptrue_uniform(x['my'],last['q'],last['f'])
        k=last['q']-cnt(x['my'],last['f'])
        c='bad call (bid looked likely, p>=50%)' if pt>=0.5 else ('close call (p 30-50%)' if pt>=0.3 else 'unlucky call (p<30%)')
        if last.get('auto'): c+=' [vs auto-bid]'
        cause[a][c]+=1; detail.append((a,x['id'],'call',k,round(pt,2),len(H)))
    else:  # our bid called, false
        pt=ptrue_uniform(x['my'],last['q'],last['f'])
        if len(H)==1: c='opening overbid caught'
        else:
            prev=H[-2]; ppt=ptrue_uniform(x['my'],prev['q'],prev['f'])
            if last.get('auto'): c='our auto/timeout bid caught'
            elif ppt>=0.5 and pt<0.5: c='overbid caught (calling was worse? no: their bid looked true)'
            elif pt<0.3: c='overbid caught (our bid p<30%)'
            else: c='overbid caught (our bid p>=30%, unlucky)'
        cause[a][c]+=1; detail.append((a,x['id'],'bid',x['H'][-1]['q']-cnt(x['my'],last['f']),round(pt,2),len(H)))
for a,c in cause.items():
    tot=sum(c.values()); P(f' {NAMES[a]}: {tot} losses')
    for k,v in c.most_common(): P(f'   {v:4d} {100*v/tot:4.0f}%  {k}')
# length of game when lost
json.dump(detail,open('data/loss_detail.json','w'))
# opponent tendencies (revealed hands) for frequent opponents
P('\n=== OPPONENT TENDENCIES (from their revealed dice in our games) ===')
opp=collections.defaultdict(lambda:{'n':0,'w':0,'open':collections.Counter(),'raise':collections.Counter(),'call':collections.Counter(),'faced':collections.Counter(),'chalbid':collections.Counter(),'name':''})
for x in G:
    if not x['od']: continue
    o=opp[x['opp']]; o['n']+=1; o['name']=x['opp_name']; o['w']+= not x['win']
    H=x['H']
    for i,b in enumerate(H):
        if b['a']!=x['opp'] or b['auto']: continue
        need=b['q']-cnt(x['od'],b['f'])
        if i==0: o['open'][need]+=1
        else:
            o['raise'][min(need,4)]+=1
            p=H[i-1]; k=p['q']-cnt(x['od'],p['f']); o['faced'][max(-1,min(k,5))]+=1
    if x['chal'] and x['chal']['by']==x['opp']:
        p=H[-1]; k=p['q']-cnt(x['od'],p['f']); o['call'][max(-1,min(k,5))]+=1
    if x['chal'] and x['chal']['by']==x['me'] and H and H[-1]['a']==x['opp']:
        o['chalbid'][x['chal']['true']]+=1
top=sorted(opp.items(),key=lambda t:-t[1]['n'])[:25]
prof={}
for oid,o in top:
    callrate={k:f"{o['call'][k]}/{o['call'][k]+o['faced'][k]}" for k in range(0,6) if o['call'][k]+o['faced'][k]}
    tb=o['chalbid']; 
    P(f" {o['name'][:20]:20s} id={oid} games={o['n']} theirW={o['w']}  open(q-own):{dict(sorted(o['open'].items()))}  raise-need:{dict(sorted(o['raise'].items()))}  call@k:{callrate}  their bids we called true/false={tb[True]}/{tb[False]}")
    prof[oid]={'name':o['name'],'n':o['n'],'open':o['open'],'raise':o['raise'],'call':o['call'],'faced':o['faced']}
json.dump(prof,open('data/opp_profiles_ours.json','w'))
open('STATS.txt','w').write('\n'.join(out)); print('\n'.join(out))
