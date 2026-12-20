"""Ordnet die Textnummern eines Blocks den Satzcodes zu: Nummer = joaat(<Gespraechsanfang><CODE>[_n]). Der Anfang wird ueber gemeinsame Zustaende gefunden."""
import numpy as np,collections
u=np.uint32; I=lambda m:u(pow(m,-1,2**32))
def unx(y,s):
    x=y.copy()
    for _ in range(32//s+1): x=y^(x>>u(s))
    return x
def unfin(h): h=h*I(32769); h=unx(h,11); return h*I(9)
def unstep(h,c): return unx(h,6)*I(1025)-u(ord(c))
ENDEN=['']+[f'_{i}' for i in range(1,30)]
def loese(H,codes,mind=3):
    """-> {code:[(teil,hash)]}, Liste Gespraeche (zustand, Anzahl)"""
    H0=unfin(np.array(sorted(H),dtype='u4')); HL=sorted(H); st=[];hi=[];ci=[];ti=[]
    C=np.array([list(c.lower().encode()) for c in codes],dtype='u4')
    for t,e in enumerate(ENDEN):
        s=H0
        for c in reversed(e): s=unstep(s,c)
        s=np.repeat(s[None],len(C),0)
        for i in (3,2,1,0): s=unx(s,6)*I(1025)-C[:,i][:,None]
        st.append(s.ravel()); ci.append(np.repeat(np.arange(len(C)),len(HL))); hi.append(np.tile(np.arange(len(HL)),len(C))); ti.append(np.full(s.size,t))
    st,ci,hi,ti=map(np.concatenate,(st,ci,hi,ti)); o=np.argsort(st,kind='stable'); st,ci,hi,ti=st[o],ci[o],hi[o],ti[o]
    v,i,n=np.unique(st,return_index=True,return_counts=True); out=collections.defaultdict(list); frei=set(range(len(HL))); G=[]; belegt=set()
    for j in np.argsort(-n,kind='stable'):
        if n[j]<mind: break
        k=[x for x in range(i[j],i[j]+n[j]) if hi[x] in frei and ci[x] not in belegt]
        # Teile muessen mit _1 beginnen und lueckenlos sein
        je=collections.defaultdict(list)
        for x in k: je[ci[x]].append((int(ti[x]),int(hi[x])))
        je={c:sorted(a) for c,a in je.items() if [t for t,_ in sorted(a)] in ([0],list(range(1,len(a)+1)))}
        if sum(map(len,je.values()))<mind: continue
        G.append((int(v[j]),len(je)))
        for c,a in je.items():
            belegt.add(c); out[codes[c]]=[(t,HL[h]) for t,h in a]; frei-={h for _,h in a}
    return out,G,[HL[x] for x in frei]
