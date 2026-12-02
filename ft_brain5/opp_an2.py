import json,os,collections,sys
os.chdir('/workspace/haloarena-strategy/ld_ft_counter_nov20')
R={2:0,3:1,4:2,5:3,6:4,1:5}
def m(d,f): return d.count(1) if f==1 else d.count(f)+d.count(1)
for A in [int(x) for x in (sys.argv[1:] or ["5845","5863","5765"])]:
    idx=json.load(open(f'idx/{A}.json'))
    idx=sorted(idx,key=lambda r:-r['id'])
    lo,hi=[int(x) for x in os.environ.get('WIN','0:999').split(':')]
    idx=idx[lo:hi]
    S=collections.Counter(); opens=collections.Counter(); need=collections.Counter(); faced=collections.defaultdict(lambda:[0,0]); chal=[]; incs=collections.Counter(); w=0;n=0
    openfaces=collections.Counter(); lastneed=collections.Counter(); switch=0; same=0; challtrue=0
    for r in idx:
        p=f"m/{r['id']}.json"
        if not os.path.exists(p): continue
        d=json.load(open(p)); bs=d.get('board_state') or {}
        ev=bs.get('events') or []
        dice=None
        for e in ev:
            if e.get('type')=='game_over': dice=e.get('revealed_dice')
        if not dice or str(A) not in dice: continue
        n+=1; w+= d.get('winner_agent_id')==A or bs.get('winner_id')==A
        me=dice[str(A)]; opp=[v for k,v in dice.items() if k!=str(A)][0]
        H=bs.get('bid_history') or []
        prev=None
        for i,b in enumerate(H):
            q,f=b['quantity'],b['face_value']
            if b['agent_id']==A:
                nd=q-m(me,f)
                if i==0:
                    opens[(q-m(me,f))]+=1
                    best=max(range(2,7),key=lambda x:(m(me,x),x))
                    openfaces['onbest' if m(me,f)==m(me,best) else 'notbest']+=1
                else:
                    need[nd]+=1
                    pq,pf=prev['quantity'],prev['face_value']
                    if f==pf: same+=1; incs[q-pq]+=1
                    else: switch+=1
                    # k they faced on prev bid
                    kf=pq-m(me,pf)+(1 if pf==1 else 0)
                    faced[kf][0]+=1
            prev=b
        # challenge
        for e in ev:
            if e.get('type')=='challenge':
                truth=e.get('bid_was_true')
                if e.get('challenger_id')==A:
                    lb=H[-1]; kf=lb['quantity']-m(me,lb['face_value'])+(1 if lb['face_value']==1 else 0)
                    faced[kf][1]+=1; chal.append((kf,truth))
                elif e.get('bidder_id')==A:
                    lb=H[-1]; lastneed[(lb['quantity']-m(me,lb['face_value']), truth)]+=1
    print(f"== {A} matches={n} wins={w}")
    print(" open need(q-own) :",sorted(opens.items())," face:",dict(openfaces))
    print(" raise need dist  :",sorted(need.items()))
    print(" same-face inc    :",sorted(incs.items()),"switches",switch,"same",same)
    print(" faced k -> [raised, challenged]:",{k:v for k,v in sorted(faced.items())})
    print(" their challenges (k,bid_true):",collections.Counter(chal))
    print(" their bids that got challenged (need,true):",sorted(lastneed.items(),key=str))
