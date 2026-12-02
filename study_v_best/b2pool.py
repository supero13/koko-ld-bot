from multiprocessing import Pool
from suite import suite
p=Pool(8)
for kw in [{'gamma':0.45,'per_opp':False},{'gamma':0.45,'per_opp':True}]:
    s,r=suite(('bayes2',kw),n=320,pool=p); print(kw, round(100*s,1), flush=True)
