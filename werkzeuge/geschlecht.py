"""Mann/Frau je Figur. Gelernt aus russischen Verben der Ich-Form, uebertragen auf alle Stimmen ueber den Fingerabdruck. -> geschlecht.json {figur:[p_frau, belege_m, belege_w, saetze]}"""
import bremse,json,os,collections,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold,cross_val_predict
from rollen import laden,geschlecht
N,E,s,f0,_=laden(); L=json.load(open('rollen.json')); ru={}
for f in ('ru_a.jsonl','ru_b.jsonl'):
    for z in open(f,encoding='utf-8'):
        try: e=json.loads(z); ru[e['name']]=e['ru']
        except ValueError: pass
F=np.array([L[n] for n in N]); y=np.full(len(N),-1); B=collections.defaultdict(lambda:[0,0])
for i,n in enumerate(N):
    if n in ru:
        m,w=geschlecht([ru[n]])
        if m!=w: y[i]=int(w>m); B[int(F[i])][int(w>m)]+=1
I=np.flatnonzero(y>=0); X=np.c_[E,np.nan_to_num(f0)[:,None]/200]; gew=1/np.sqrt(np.bincount(F)[F[I]])
K=LogisticRegression(C=.3,max_iter=2000,class_weight='balanced'); p=cross_val_predict(K,X[I],y[I],groups=F[I],cv=GroupKFold(8),method='predict_proba')[:,1]   # unbekannte Figuren
print('Belege',len(I),'davon Frau',int(y[I].sum()),'Satz richtig',round(float(((p>.5)==y[I]).mean()),3))
K.fit(X[I],y[I]); P=K.predict_proba(X)[:,1]; R={}; gut=ges=0
pf=dict(zip(I.tolist(),p)); 
for k in set(F.tolist()):
    J=np.flatnonzero(F==k); b=B[k]; q=float(np.average(P[J],weights=s[J].clip(.3,5))); e=q
    if sum(b)>=3: e=(b[1]+q)/(sum(b)+1); h=[pf[j] for j in J if j in pf]; ges+=1; gut+=(np.mean(h)>.5)==(b[1]>b[0])
    R[k]=[round(e,2),b[0],b[1],len(J)]
print('Figuren mit Belegen',ges,'ohne eigene Belege richtig geraten',gut); json.dump(R,open('geschlecht.json','w'))
print('uneindeutige Belege',[(k,v) for k,v in R.items() if min(v[1],v[2])>=2 and .25<v[2]/(v[1]+v[2])<.75])
