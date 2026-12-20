"""Stimmabdruecke -> grobe Stimmgruppen fig_0.5.npy"""
import bremse,numpy as np,collections
from sklearn.cluster import MiniBatchKMeans,AgglomerativeClustering
d=np.load('stimmen.npz'); N=d['name'];E=d['e'];f=d['f0'];s=d['sek']; E=E-E.mean(0); E/=np.linalg.norm(E,axis=1,keepdims=True)
g=s>1.2; k=MiniBatchKMeans(1500,random_state=0,batch_size=8192,n_init=2).fit(E[g]); C=k.cluster_centers_; l0=k.predict(E)
C=C/np.linalg.norm(C,axis=1,keepdims=True)
L=AgglomerativeClustering(None,metric='cosine',linkage='average',distance_threshold=.5).fit_predict(C)[l0]; np.save('fig_0.5.npy',L)
sek=collections.Counter()
for a,b in zip(L,s): sek[a]+=b
print('Gruppen',len(set(L)),'groesste (Nummer, Stunden, Tonhoehe)',[(int(a),round(b/3600,1),round(float(np.median(f[(L==a)&(f>0)])))) for a,b in sek.most_common(12)])
for a,_ in sek.most_common(4): print('anhoeren: Gruppe',a,N[L==a][:6].tolist())
