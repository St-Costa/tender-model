import json, sys, statistics as st
def vals(n,k):
    v=n.get(k)
    if v is None: return []
    if isinstance(v,dict): return [x for l in v.values() for x in l]
    return v if isinstance(v,list) else [v]
print(f"{'country':7} {'N':>5} {'1lot':>6} {'nBid':>5} {'est':>5} {'win':>5} {'low':>5} {'high':>5} {'low+hi':>6} {'name':>5} {'id':>5} {'size':>5} {'tndr>w':>6} {'rank':>5} {'medBid':>6}")
for c in sys.argv[1:]:
    d=json.load(open(c+'.json')); N=len(d)
    def has(k): return sum(1 for n in d if vals(n,k))
    single=sum(1 for n in d if len(set(vals(n,'result-lot-identifier')))<=1)
    def noff(n):
        codes=vals(n,'received-submissions-type-code'); v=vals(n,'received-submissions-type-val')
        return [int(float(x)) for cd,x in zip(codes,v) if cd=='tenders']
    nn=sum(1 for n in d if noff(n))
    est=sum(1 for n in d if vals(n,'estimated-value-lot') or vals(n,'estimated-value-proc'))
    both=sum(1 for n in d if vals(n,'tender-value-lowest') and vals(n,'tender-value-highest'))
    more=sum(1 for n in d if len(set(vals(n,'organisation-name-tenderer')))>len(set(vals(n,'winner-name'))) )
    allo=[x for n in d for x in noff(n)]
    med=st.median(allo) if allo else 0
    p=lambda x: f"{100*x/N:4.0f}%"
    print(f"{c:7} {N:5} {p(single):>6} {p(nn):>5} {p(est):>5} {p(has('tender-value')):>5} {p(has('tender-value-lowest')):>5} {p(has('tender-value-highest')):>5} {p(both):>6} {p(has('winner-name')):>5} {p(has('winner-identifier')):>5} {p(has('winner-size')):>5} {p(more):>6} {p(has('tender-rank')):>5} {med:6}")
