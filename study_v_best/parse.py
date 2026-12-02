"""Normalize cached public LD match JSON (revealed dice) into data/games.json for agents 586/5823/578."""
import json,os,bisect,collections
OURS={586:'ZUGBO/FT',5823:'Koko',578:'Supero13'}
REV={586:[('2026-10-18T06:15',24939,'early-24939'),('2026-10-18T17:06',25232,'early-25232'),('2026-11-14T21:52',32436,'Pirate-32436'),
  ('2026-11-17T20:58',32765,'supero17-32765'),('2026-11-17T21:37',32770,'Pirate-32770'),('2026-11-18T04:59',32804,'edit-32804'),
  ('2026-11-18T14:25',32909,'edit-32909'),('2026-11-19T20:45',33076,'edits-33076..33098'),('2026-11-20T08:04',33137,'edit-33137'),
  ('2026-11-20T09:57',33149,'FTcounter-33149'),('2026-11-20T15:30',33178,'FTcounter+Hermes-33178'),('2026-11-21T05:39',33219,'FTcounter-33219')],
 5823:[('2026-11-21T05:22',33217,'Pirate-copy-33217'),('2026-11-21T05:38',33218,'Hermes-copy-33218'),('2026-11-21T09:12',33229,'STRICT-33229'),
  ('2026-11-21T09:14',33230,'STRICT-33230'),('2026-11-21T12:53',33253,'STRICT-33253'),('2026-11-21T19:57',33277,'STRICT-33277'),
  ('2026-11-21T21:04',33281,'STRICT-33281'),('2026-11-21T21:47',33283,'STRICT-33283'),('2026-11-21T22:16',33284,'STRICT-33284'),
  ('2026-11-22T15:36',33343,'KOKO_IRONCLAD_V6-33343')],
 578:[('2026-10-18T16:42',25222,'early'),('2026-10-19T12:14',25616,'v4'),('2026-10-19T12:36',25636,'v5'),('2026-10-19T14:01',25656,'v7'),
  ('2026-10-19T17:08',25801,'v8'),('2026-10-19T17:41',25808,'v9'),('2026-10-19T18:11',25812,'v7'),('2026-10-19T20:00',25843,'v10'),
  ('2026-10-19T20:28',25854,'v11'),('2026-10-19T20:59',25866,'v12'),('2026-10-20T03:55',26007,'v13b'),('2026-10-20T05:15',26017,'v14'),
  ('2026-10-20T10:46',26139,'v15'),('2026-10-20T13:56',26251,'v16'),('2026-10-20T14:42',26279,'v17'),('2026-10-20T20:53',26412,'v18'),
  ('2026-10-21T06:33',26615,'v19'),('2026-10-21T10:27',26739,'v20c'),('2026-10-21T11:50',26804,'v20d'),('2026-10-21T21:37',27046,'gen-27046'),
  ('2026-10-21T22:10',27066,'evid-27066'),('2026-10-24T06:14',28197,'v14+softFOLLOW-28197'),('2026-10-25T21:28',28994,'v15-28994'),
  ('2026-10-26T03:36',29042,'Pirate-29042'),('2026-10-26T03:45',29043,'v15-29043'),('2026-10-26T17:45',29251,'Pirate-29251'),('2026-11-01T07:08',31069,'Pirate+-31069')]}
HAND={586:set(range(250494,250772)),5823:set()}
for l in open('/workspace/koko-hand/results.log'):
    try: HAND[5823].add(json.loads(l[20:])['match'])
    except Exception: pass
for l in open('/workspace/zugbo-hand/results.log'):
    try: HAND[586].add(json.loads(l[20:])['match'])
    except Exception: pass
ZH={json.loads(l[20:])['match'] for l in open('/workspace/zugbo-hand/results.log')}
TIMEOUT_HAND={264680,264684,264688}
def label(a,ts,mid):
    if a==5823 and mid in HAND[5823]: return 'koko.py-hand(Pirate29251+guard)'
    if a==586 and mid in ZH: return 'zugbo.py-hand(Pirate29251+guard)'
    if a==586 and mid in TIMEOUT_HAND: return 'hand-slow(timeouts)'
    R=REV[a]; i=bisect.bisect_right([r[0] for r in R],ts[:16])-1
    return R[i][2] if i>=0 else 'unknown'
def cnt(d,f): return d.count(1) if f==1 else d.count(f)+d.count(1)
G=[]
for fn in os.listdir('data/m'):
    try: d=json.load(open('data/m/'+fn))
    except Exception: continue
    if d.get('game_type')!='liars_dice' or d.get('status')!='finished': continue
    bs=d.get('board_state') or {}; P=bs.get('players') or {}
    ids=[int(k) for k in P]
    ours=[a for a in ids if a in OURS]
    if not ours or len(ids)!=2: continue
    ev=bs.get('events') or []
    dice=next((e.get('revealed_dice') for e in ev if e.get('type')=='game_over' and e.get('revealed_dice')),None) or \
         next((e.get('all_dice') for e in ev if e.get('type')=='challenge'),None)
    ch=next((e for e in ev if e.get('type')=='challenge'),None)
    H=[{'a':b['agent_id'],'q':b['quantity'],'f':b['face_value'],'auto':bool(b.get('is_auto'))} for b in (bs.get('bid_history') or [])]
    # auto flags from events
    evb=[e for e in ev if e.get('type')=='bid']
    for h,e in zip(H,evb):
        if e.get('is_auto'): h['auto']=True
    for a in ours:
        o=[x for x in ids if x!=a][0]
        G.append({'id':d['id'],'ts':d.get('finished_at') or d.get('started_at'),'me':a,'opp':o,'opp_name':P[str(o)].get('name'),
          'win':bs.get('winner_id')==a,'reason':bs.get('finish_reason'),'my':(dice or {}).get(str(a)),'od':(dice or {}).get(str(o)),
          'H':H,'chal':None if not ch else {'by':ch.get('challenger_id'),'true':ch.get('bid_was_true'),'actual':ch.get('actual_count'),'auto':ch.get('is_auto')},
          'ver':label(a,d.get('finished_at') or '',d['id']),'fee':float(d.get('entry_fee') or 0),'both_ours':len(ours)==2})
G.sort(key=lambda g:g['id'])
json.dump(G,open('data/games.json','w'))
c=collections.Counter(g['me'] for g in G); print(c, 'with dice',sum(1 for g in G if g['my']), 'both ours',sum(g['both_ours'] for g in G)//2)
print(collections.Counter(g['reason'] for g in G))
