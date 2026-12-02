import json,os,sys,collections
root='/workspace/haloarena-strategy'
found={}
for dp,dn,fn in os.walk(root):
    if 'study_v_best' in dp: continue
    for f in fn:
        if not f.endswith('.json') or not f[:-5].isdigit(): continue
        p=os.path.join(dp,f)
        try: d=json.load(open(p))
        except Exception: continue
        if not isinstance(d,dict) or d.get('game_type')!='liars_dice': continue
        bs=d.get('board_state') or {}
        ids=set(str(k) for k in (bs.get('players') or {}))
        for a in ('578','586','5823'):
            if a in ids: found.setdefault(a,{})[d['id']]=p
for a,v in found.items(): print(a,len(v))
json.dump(found,open('data/cache_index.json','w'))
