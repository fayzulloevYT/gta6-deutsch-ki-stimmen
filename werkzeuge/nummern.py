"""Gespraeche aus einem Textblock: Nummer = joaat(<Anfang><n>), n laeuft ab Start lueckenlos"""
import numpy as np,collections
from loesen import *
def strip(h0,t):
    s=h0
    for c in reversed(t): s=unstep(s,c)
    return s
def gespraeche(B,fmt=('{}','{:02d}','{:03d}'),start=(0,1),maxn=400,mind=2):
    H=np.array(sorted(B),dtype='u4'); H0=unfin(H); aus=[]
    for f in fmt:
        st=np.concatenate([strip(H0,f.format(n)) for n in range(maxn)]); num=np.repeat(np.arange(maxn),len(H)); hi=np.tile(np.arange(len(H)),maxn)
        o=np.lexsort((num,st)); st,num,hi=st[o],num[o],hi[o]; v,i,c=np.unique(st,return_index=True,return_counts=True)
        for j in np.flatnonzero(c>=mind):
            z=dict(zip(num[i[j]:i[j]+c[j]].tolist(),hi[i[j]:i[j]+c[j]].tolist()))
            for a in start:
                n=a
                while n in z: n+=1
                if n-a>=mind: aus.append((n-a,f,a,int(v[j]),[int(H[z[k]]) for k in range(a,n)]))
    aus.sort(key=lambda x:-x[0]); frei=set(B); G=[]
    for L,f,a,v,k in aus:
        if all(h in frei for h in k): G.append((L,f,a,v,k)); frei-=set(k)
    return G,frei
