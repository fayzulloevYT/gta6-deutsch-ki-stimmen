"""Alle Bloecke zuordnen -> zu_alles.jsonl (je Block eine Zeile, abbrechbar). alles_zuordnen.py [max Bloecke]"""
import bremse,json,os,re,sys,time,pickle,collections,numpy as np
from pfade import STIMMEN_MOD
names=[z.split('\t')[0] for z in open(STIMMEN_MOD+'/orig_levels.tsv',encoding='utf-8')]
from speicher_j import joaat
import zuordnen as zo
A=pickle.load(open('texte2.pkl','rb')); d=np.load('stimmen.npz'); sek=dict(zip(d['name'].tolist(),d['sek'].tolist())); ru={}
for f in ('ru_a.jsonl','ru_b.jsonl'):
    for z in open(f,encoding='utf-8'):
        try: e=json.loads(z); ru[e['name']]=e['ru']
        except ValueError: pass
G=collections.defaultdict(list)
for n in names:
    m=re.match(r'^(.+)_[A-Z]{4}_\d\d$',n)
    if m and n in sek:
        b=re.sub('AU$','',m[1]); h=next((x for x in (m[1],b,b+'AU') if joaat(x) in A),None)
        if h: G[h].append(n)
aus='zu_alles.jsonl'; fertig={json.loads(z)['block'] for z in open(aus,encoding='utf-8')} if os.path.exists(aus) else set()
voll=[b for b,v in G.items() if b not in fertig and A[joaat(b)] and sum(n in ru for n in v)>=.97*len(v)]; print('Bloecke',len(G),'fertig',len(fertig),'jetzt moeglich',len(voll),flush=True)
MU='mitte.npz'                       # eine gemeinsame Mitte fuer alle Bloecke
if not os.path.exists(MU):
    r=np.random.default_rng(0); T=[zo.sauber(t) for v in A.values() for t in v.values()]; T=[T[i] for i in r.choice(len(T),4000,False)]; R=list(ru.values()); R=[R[i] for i in r.choice(len(R),4000,False)]
    np.savez(MU,t=zo.vek(T,'deu_Latn').mean(0),r=zo.vek(R,'rus_Cyrl').mean(0))
m=np.load(MU); mu=(m['t'],m['r']); voll.sort(key=lambda b:len(G[b])); voll=voll[-int(sys.argv[1]):] if len(sys.argv)>1 else voll
with open(aus,'a',encoding='utf-8') as o:
    for k,b in enumerate(voll):
        t=time.time(); a=sorted(G[b]); Z,T,_=zo.gruppe(A[joaat(b)],a,ru,sek,mu); o.write(json.dumps(dict(block=b,aufnahmen=len(a),texte=len(T),paare=Z),ensure_ascii=False)+'\n'); o.flush()
        print(k+1,b,'Aufnahmen',len(a),'Texte',len(T),'zugeordnet',len(Z),'schwach',sum(x[2]<.3 for x in Z),round(time.time()-t),'s',flush=True)
