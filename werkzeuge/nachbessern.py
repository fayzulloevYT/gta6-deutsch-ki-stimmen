"""Undeutliche Saetze (<0.75) aus dem Zwischenstand nehmen, damit runde.py sie neu spricht; beim zweiten Aufruf ('wahl') je Satz die bessere Fassung behalten"""
import json,sys
o=sys.argv[1]; P={r[1]:r[0] for r in json.load(open(o+'/pruefung.json',encoding='utf-8'))}; Z=[json.loads(z) for z in open(o+'/saetze.jsonl',encoding='utf-8')]
if len(sys.argv)<3:
    s=[z for z in Z if P.get(z['name'],1)<.75]; json.dump([(z,P[z['name']]) for z in s],open(o+'/alt.json','w')); n={z['name'] for z in s}; Z=[z for z in Z if z['name'] not in n]; print('neu sprechen',len(s))
else:
    alt={z['name']:(z,q) for z,q in json.load(open(o+'/alt.json'))}; da={z['name'] for z in Z}; c=0
    for i,z in enumerate(Z):
        if z['name'] in alt and alt[z['name']][1]>P.get(z['name'],0): Z[i]=alt[z['name']][0]; c+=1
    Z+=[z for n,(z,_) in alt.items() if n not in da]; print('verbessert',len(alt)-c)
    weg=[z['name'] for z in Z if max(P.get(z['name'],0),alt.get(z['name'],(0,0))[1])<.5]; Z=[z for z in Z if z['name'] not in weg]; print('bleibt Englisch',weg)
open(o+'/saetze.jsonl','w',encoding='utf-8').write(''.join(json.dumps(z,ensure_ascii=False)+'\n' for z in Z))
