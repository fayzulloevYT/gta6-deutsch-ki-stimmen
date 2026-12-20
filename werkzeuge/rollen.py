"""Pro Mission die zerfallenen Stimmgruppen wieder zusammenlegen -> rollen.json {name: figur}. Geschlecht aus russischen Verben (я сделал / сделала)."""
import numpy as np,json,collections,re
from sklearn.cluster import AgglomerativeClustering
HAUPT={10:'m',4:'w'}                       # Nummern der Gruppen von Jason und Lucia aus figuren.py (nach eigenem Lauf pruefen!); duerfen nie miteinander verschmelzen
def laden():
    d=np.load('stimmen.npz'); N=[str(x) for x in d['name']]; E=d['e'].astype('f4'); E-=E.mean(0); E/=np.linalg.norm(E,axis=1,keepdims=True); return N,E,d['sek'],d['f0'],np.load('fig_0.5.npy')
def nr(x): return x/(np.linalg.norm(x,axis=-1,keepdims=True)+1e-9)
def mission(X,s,F,ges):
    """X Fingerabdruecke einer Mission, F globale Gruppe je Satz -> neue Figur je Satz"""
    W=s.clip(.5,6)[:,None]; gr=[k for k,c in collections.Counter(F.tolist()).most_common() if c>=3 or k in HAUPT]
    if len(gr)<2: return F.copy()
    C=nr(np.stack([(X*W)[F==k].sum(0) for k in gr])); D=1-C@C.T
    a=[gr.index(h) for h in HAUPT if h in gr]
    for i in a:
        for j in a:
            if i!=j: D[i,j]=2.
    m=AgglomerativeClustering(None,metric='precomputed',linkage='average',distance_threshold=.48).fit_predict(np.maximum(D,0)); name={}
    for c in set(m):
        g=[gr[i] for i in np.flatnonzero(m==c)]; h=[x for x in g if x in HAUPT]; name[c]=h[0] if h else max(g,key=lambda k:(F==k).sum())
    L=np.array([name[m[gr.index(k)]] if k in gr else -1 for k in F]); ids=sorted(set(L.tolist())-{-1})
    for _ in range(3):
        C=nr(np.stack([(X*W)[L==k].sum(0) for k in ids])); S=X@C.T; b=S.argmax(1); alt=np.array([S[i,ids.index(l)] if l in ids else -1 for i,l in enumerate(L)])
        neu=np.where((S.max(1)>alt+.12)&(S.max(1)>.3),np.array(ids)[b],L)   # nur klar bessere Wechsel
        if (neu==L).all(): break
        L=neu; ids=sorted(set(L.tolist())-{-1})
    return np.where(L==-1,F,L)
MW=re.compile(r'\bя\s+(?:\w+\s+){0,2}?(\w{2,}(?:[аяеиоуы])л(а|ась|ся)?)\b')
def geschlecht(texte):
    m=w=0
    for t in texte:
        for x in MW.finditer(t.lower().replace('ё','е')):
            if x[2] in('а','ась'): w+=1
            else: m+=1
    return m,w
if __name__=='__main__':
    N,E,s,f0,F=laden(); ges=collections.Counter(F.tolist()); G=collections.defaultdict(list)
    for i,n in enumerate(N): G[re.sub(r'_[A-Z]{4}_\d\d$','',n)].append(i)
    L=F.copy()
    for g,I in G.items(): I=np.array(I); L[I]=mission(E[I],s[I],F[I],ges)
    json.dump(dict(zip(N,L.tolist())),open('rollen.json','w')); c=collections.Counter(L.tolist())
    print('Figuren vorher',len(ges),'nachher',len(c),'geaendert',int((L!=F).sum())); print('groesste',c.most_common(12))
