"""Findet im laufenden Spiel das Verzeichnis der Textbloecke. Nur lesen."""
from speicher import *
from pfade import STIMMEN_MOD
import struct
names=[z.split('\t')[0] for z in open(STIMMEN_MOD+'/orig_levels.tsv',encoding='utf-8')]
G={}
for n in names:
    m=re.match(r'^(.+)_[A-Z]{4}_\d\d$',n)
    if m:
        for b in (m[1],re.sub('AU$','',m[1])): G[joaat(b)]=b
def finde():
    """Feld {u64 Zeiger,u32 Nummer,0}: Anfang und Ende um BIL_PREGAU herum"""
    for a in suche([struct.pack('<II',joaat('BIL_PREGAU'),0)],60)[struct.pack('<II',joaat('BIL_PREGAU'),0)]:
        d=lies(a-8-1600,3200); 
        if len(d)<3200: continue
        e=[struct.unpack_from('<QII',d,i) for i in range(0,3200,16)]
        if all(z==0 for _,_,z in e) and all(x[1]<y[1] for x,y in zip(e,e[1:])) and all(p<2**40 for p,_,_ in e):
            lo=hi=a-8
            while True:
                x=struct.unpack('<QII',lies(lo-16,16)); y=struct.unpack('<QII',lies(lo,16))
                if x[2] or not x[1] or x[1]>=y[1] or x[0]>2**40: break
                lo-=16
            while True:
                x=struct.unpack('<QII',lies(hi+16,16)); y=struct.unpack('<QII',lies(hi,16))
                if x[2] or x[1]<=y[1] or x[0]>2**40: break
                hi+=16
            return lo,(hi-lo)//16+1
