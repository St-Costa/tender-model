import json, re, math, collections, numpy as np, sys
from scipy.optimize import minimize
D=sys.argv[1]
def vals(n,k):
    v=n.get(k)
    if v is None: return []
    if isinstance(v,dict): return [x for l in v.values() for x in l]
    return v if isinstance(v,list) else [v]
norm=lambda s: re.sub(r'\s+',' ',re.sub(r'\b(ab|aktiebolag|publ)\b','',s.lower().replace('(publ)',''))).strip(' .,')
G=[]
for n in json.load(open(D+'/SWE.json')):
    if len(set(vals(n,'result-lot-identifier')))!=1 or any(x!='none' for x in vals(n,'framework-agreement-lot')): continue
    T=sorted({norm(x) for x in vals(n,'organisation-name-tenderer')}); W={norm(x) for x in vals(n,'winner-name')}
    codes=vals(n,'received-submissions-type-code'); v=vals(n,'received-submissions-type-val')
    k=[int(float(x)) for cd,x in zip(codes,v) if cd=='tenders']
    if not k or abs(len(T)-k[0])>1 or len(W)!=1 or not W<=set(T) or len(T)<2: continue
    val=vals(n,'tender-value'); est=vals(n,'estimated-value-proc') or vals(n,'estimated-value-lot')
    V=float(val[0]) if val and float(val[0])>0 else (float(est[0]) if est else None)
    G.append(dict(id=n['publication-number'],T=T,w=list(W)[0],V=V,buyer=vals(n,'buyer-name')[:1],cpv=vals(n,'classification-cpv')[:1],crit=vals(n,'award-criterion-type-lot')[:1]))
firms=sorted({t for g in G for t in g['T']}); ix={f:i for i,f in enumerate(firms)}
tau2=0.5  # prior variance (MAP ~ simplified hierarchical Bayes)
def nll(th):
    L=0; gr=np.zeros_like(th)
    for g in G:
        idx=[ix[t] for t in g['T']]; z=th[idx]; m=z.max(); e=np.exp(z-m); p=e/e.sum()
        L-= z[g['T'].index(g['w'])]-m-math.log(e.sum())
        gr[idx]+=p; gr[ix[g['w']]]-=1
    return L+(th**2).sum()/(2*tau2), gr+th/tau2
th=minimize(nll,np.zeros(len(firms)),jac=True,method='L-BFGS-B').x
c,M=0.005,0.05; pstar=c/M
acc=collections.defaultdict(lambda: dict(bids=0,wins=0,exp=0.0,low=0,lowwins=0,cost=0.0,examples=[]))
for g in G:
    idx=[ix[t] for t in g['T']]; z=th[idx]; p=np.exp(z-z.max()); p/=p.sum()
    for t,pi in zip(g['T'],p):
        a=acc[t]; a['bids']+=1; a['exp']+=pi; a['wins']+=(t==g['w'])
        if pi<pstar:
            a['low']+=1; a['lowwins']+=(t==g['w'])
            if g['V']: a['cost']+=(c-pi*M)*g['V']
            a['examples'].append((pi,g['id'],g['buyer'],len(g['T']),g['V'],[x for x in g['T'] if x!=t][:3]))
print('tenders',len(G),'firms',len(firms))
rows=sorted(((t,a) for t,a in acc.items() if a['bids']>=5),key=lambda x:-x[1]['cost'])
print(f"{'firm':38} bids wins strength  bids<10% (won)  avoidable cost MSEK")
for t,a in rows[:20]:
    print(f"{t[:38]:38} {a['bids']:3} {a['wins']:4} {th[ix[t]]:+.2f}  {a['low']:4} ({a['lowwins']})        {a['cost']/1e6:6.1f}")
for name in [r[0] for r in rows[:2]]:
    a=acc[name]; print('\nExample low-probability tenders for',name)
    for pi,i,b,n,V,oth in sorted(a['examples'])[:4]: print(f"  p={pi:.1%}  {i}  {b}  {n} bidders  value {V/1e6 if V else 0:.0f} MSEK  against {oth}")
