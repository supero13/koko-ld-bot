import json,urllib.request,time,os,sys
from concurrent.futures import ThreadPoolExecutor
B='https://haloarena.ai/api/v1/games/matches/'
os.makedirs('data/m',exist_ok=True)
cache=json.load(open('data/cache_index.json'))
def get(u):
    for i in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research'}),timeout=30))
        except Exception as e: time.sleep(2+i)
def index(aid):
    rows=[];u=f'{B}?agent_id={aid}&game_type=liars_dice&status=finished'
    while u:
        j=get(u)
        if not j: break
        rows+=j['results'];u=j.get('next')
    json.dump(rows,open(f'data/idx_{aid}.json','w'));return rows
def det(m):
    p=f'data/m/{m}.json'
    if os.path.exists(p): return
    for a in cache.values():
        if str(m) in a:
            os.link(a[str(m)],p) if False else open(p,'w').write(open(a[str(m)]).read()); return
    d=get(f'{B}{m}/')
    if d and (d.get('board_state') or {}).get('finished'): json.dump(d,open(p,'w'))
for aid in sys.argv[1:]:
    rows=index(aid);print(aid,len(rows),flush=True)
    with ThreadPoolExecutor(8) as ex: list(ex.map(det,[r['id'] for r in rows]))
    print('done',aid,flush=True)
