"""Zuordnung + Rollen + Geschlecht -> Sprechauftrag. auftrag.py <zuordnung.json> <auftrag.jsonl> ; legt stimmen/<figur>.wav-Wahl in besetzung.json fest (bleibt danach gleich)"""
import bremse,json,os,sys,collections,numpy as np
Z=json.load(open(sys.argv[1],encoding='utf-8')); L=json.load(open('rollen.json')); G={int(k):v for k,v in json.load(open('geschlecht.json')).items()}; V=json.load(open('stimmen/liste.json',encoding='utf-8'))
# Nummern aus figuren.py: 10 Jason, 4 Lucia, 30 der Vater aus der Geburtsmission. Nach einem eigenen Lauf pruefen.
B={int(k):v for k,v in json.load(open('besetzung.json')).items()} if os.path.exists('besetzung.json') else {}
lu=[k for k in V if k.startswith('lucia') and V[k]['ok']]; B.setdefault(10,'jason'); B.setdefault(30,'mattia'); B.setdefault(4,min(lu,key=lambda k:V[k]['hz']))
d=np.load('stimmen.npz'); sek=dict(zip(d['name'].tolist(),d['sek'].tolist())); hz=collections.defaultdict(list)
for n,f in zip(d['name'].tolist(),d['f0'].tolist()):
    if f>0: hz[L[n]].append(f)
pal={g:sorted([k for k in V if k[0]==g and k[1:].isdigit() and V[k]['ok']],key=lambda k:V[k]['hz']) for g in 'mw'}; zahl=collections.Counter(B.values())
for f in sorted(G,key=lambda f:-G[f][3]):          # grosse Figuren zuerst: jede bekommt die am wenigsten benutzte, in der Hoehe naechste Stimme
    if f in B: continue
    g='w' if G[f][0]>.5 else 'm'; alle=sorted(np.median(hz[k]) for k in G if hz[k] and (G[k][0]>.5)==(g=='w')); r=np.searchsorted(alle,np.median(hz[f]))/max(1,len(alle)-1) if hz[f] else .5
    P=pal[g]; B[f]=min(P,key=lambda k:(zahl[k],abs(P.index(k)/max(1,len(P)-1)-r))); zahl[B[f]]+=1
json.dump(B,open('besetzung.json','w'))
n=0; ohne=0
with open(sys.argv[2],'w',encoding='utf-8') as o:
    for z in Z:
        t=z[1].replace('\u200b','').strip(); d=sek.get(z[0])
        if '♪' in t or not any(c.isalpha() for c in t) or z[0] not in L or (d and len(t)/16>2*d+1): ohne+=1; continue   # Gesang und viel zu lange (falsch zugeordnete) bleiben Englisch
        o.write(json.dumps(dict(name=z[0],text=t,fig=B[L[z[0]]],sek=round(sek.get(z[0],0),2) or None,rang=z[7] if len(z)>7 else 0),ensure_ascii=False)+'\n'); n+=1
print('Saetze',n,'ohne Sprache',ohne,'| Besetzung hier',collections.Counter(B[L[z[0]]] for z in Z if z[0] in L).most_common(12))
