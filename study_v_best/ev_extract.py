import json,sys,os
t=open(sys.argv[1]).read()
i=t.find('{');d=json.JSONDecoder(strict=False).raw_decode(t[i:])[0]
p='data/ev578.json'; cur=json.load(open(p)) if os.path.exists(p) else {}
for m in d['items']: cur[str(m['match_id'])]=m
json.dump(cur,open(p,'w')); print(len(cur), d['items'][-1]['finished_at'][:16], d.get('next_cursor'))
