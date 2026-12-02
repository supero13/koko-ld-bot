#!/usr/bin/env python3
import collections, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ldcore import cnt, best_face
from open_bid import open_action
from bayes import Bayes2

R=[]
def t(name,c,info=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ")+name+(f" | {info}" if info else ""))

rng=random.Random(0)
qty=collections.Counter(); face=collections.Counter(); qf=collections.Counter()
held_ok=0; grounded=0; bluff_low=0; zero_face_q3=0; face1=0; n=2000
for i in range(n):
    d=[rng.randint(1,6) for _ in range(5)]
    a=open_action(d, random.Random(i))
    assert a[0]=='b'
    q,f=a[1],a[2]
    if f==1: face1+=1
    qty[q]+=1; face[f]+=1; qf[(q,f)]+=1
    raw_held=d.count(f)>0
    m=cnt(d,f)
    if raw_held or m>=1: held_ok+=1
    if raw_held and q in (m, max(1,m-1), m+1 if m==1 else m):
        grounded+=1
    if q<=2 and m < q: bluff_low+=1
    if m==0 and q>=3: zero_face_q3+=1

t("never face 1", face1==0, str(face1))
t("quantity is not always 3", qty[3]/n < 0.45, dict(qty))
t("quantities 1,2,3 all appear", all(qty[q]>0 for q in (1,2,3)), dict(qty))
t("several faces used", len(face)>=4, dict(face))
t("no 3-of-nothing opens", zero_face_q3==0, str(zero_face_q3))
t("most opens on a held face", held_ok/n >= 0.75, f"{held_ok}/{n}")
t("quantity 3 share is modest", qty[3]/n < 0.4, f"{qty[3]/n:.2f}")
# Bayes2 open_style=varied uses helper; bayes style still can open at 3
B_old=Bayes2(gamma=0.45, per_opp=False, open_style='bayes')
B_new=Bayes2(gamma=0.45, per_opp=False, open_style='varied')
old3=new3=0; N=400
for i in range(N):
    d=[random.Random(1000+i).randint(1,6) for _ in range(5)]
    ao=B_old.act(d,[],0,None, rng=random.Random(i))
    an=B_new.act(d,[],0,None, rng=random.Random(i))
    if ao[0]=='b' and ao[1]==3: old3+=1
    if an[0]=='b' and an[1]==3: new3+=1
    # mid-hand: same action (opening only)
    mid=[(1,2,4)]
    # evaluate path shouldn't crash
    B_new.act(d, mid, 0, None, rng=random.Random(i))
t("old style still often opens at 3 (tell still there if not adopted)", old3/N > 0.6, f"{old3}/{N}")
t("new style opens at 3 less often than old", new3 < old3, f"new {new3}/{N} old {old3}/{N}")
# mid-hand unchanged: same evaluate winner
same=0
for i in range(80):
    rng=random.Random(50+i)
    d=[rng.randint(1,6) for _ in range(5)]
    H=[(1, rng.randint(1,4), rng.randint(2,6))]
    if B_old.act(d,H,0,None)==B_new.act(d,H,0,None): same+=1
t("mid-hand acts match old vs new (opening-only change)", same==80, f"{same}/80")
print(f"\nopen dist n={n} qty={dict(qty)} face={dict(sorted(face.items()))}")
print(f"{sum(R)}/{len(R)} passed")
sys.exit(0 if all(R) else 1)
