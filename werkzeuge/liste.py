"""zu_alles.jsonl -> zu_flach.json fuer auftrag.py: Hauptmissionen zuerst, ganz unsichere Paare (<.1) bleiben Englisch. Meldet Stimmen, die nicht zum Geschlecht passen."""
import bremse,json,os
H={'INT','BIL','AIR','BAN','MNY','CLB','ANT','ROB','MTL','COA','CON','CTI','SFH'}
P=[]; weg=0
for z in open('zu_alles.jsonl',encoding='utf-8'):
    b=json.loads(z)
    for p in b['paare']:
        if p[2]<.1: weg+=1; continue
        P.append(p[:7]+[0 if b['block'].split('_')[0] in H else 1])
assert len({p[0] for p in P})==len(P)
json.dump(P,open('zu_flach.json','w',encoding='utf-8'),ensure_ascii=False); print('Paare',len(P),'weggelassen',weg,'Haupt',sum(p[7]==0 for p in P))
G={int(k):v for k,v in json.load(open('geschlecht.json')).items()}; B={int(k):v for k,v in json.load(open('besetzung.json')).items()} if os.path.exists('besetzung.json') else {}
w=lambda v:v[0]=='w' or v.startswith('lucia'); F=[f for f in B if f in G and w(B[f])!=(G[f][0]>.5)]
print('besetzt',len(B),'von',len(G),'falsches Geschlecht',[(f,B[f],G[f]) for f in F])
for f in F: del B[f]
json.dump(B,open('besetzung.json','w'))
