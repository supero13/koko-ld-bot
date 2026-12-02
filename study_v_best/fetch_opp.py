import json,urllib.request,time,os,sys,glob
from concurrent.futures import ThreadPoolExecutor
B='https://haloarena.ai/api/v1/games/matches/'
old={os.path.basename(p):p for p in glob.glob('/workspace/haloarena-strategy/**/m/*.json',recursive=True)}
def get(u):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research'}),timeout=30))
        except Exception: time.sleep(2+i)
def det(m):
    p=f'data/om/{m}.json'
    if os.path.exists(p) or os.path.exists(f'data/m/{m}.json'): return
    if f'{m}.json' in old: open(p,'w').write(open(old[f'{m}.json']).read()); return
    d=get(f'{B}{m}/')
    if d: json.dump(d,open(p,'w'))
for aid in sys.argv[2:]:
    rows=[];u=f'{B}?agent_id={aid}&game_type=liars_dice&status=finished';pg=0
    while u and pg<int(sys.argv[1]):
        j=get(u)
        if not j: break
        rows+=j['results'];u=j.get('next');pg+=1
    with ThreadPoolExecutor(8) as ex: list(ex.map(det,[r['id'] for r in rows]))
    print(aid,len(rows),flush=True)
