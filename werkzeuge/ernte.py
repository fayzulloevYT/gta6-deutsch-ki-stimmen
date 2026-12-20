"""Liest die deutschen Untertitel aus dem laufenden Spiel -> texte2.pkl {hash(Block):{hash(Text):Text}}. Nur lesen.
   Aufruf bei laufendem Spiel (Spielstand geladen). Braucht den VISE-Lader; die Stimmen-Mod muss dabei AUS sein."""
import bremse; from speicher import *
import struct,pickle,os,time
from pfade import VODKA
def teil2(p2):
    b2=p2&~0xffff; y=b''
    for k in range(16):                      # bis 1 MB, endet am Ende der lesbaren Seiten
        s=lies(b2+k*65536,65536)
        if len(s)!=65536: break
        y+=s
    return b2,y
def block(p):
    o=lies(p,64)
    if len(o)<48: return None
    tab,_,basis,_,_,gr=struct.unpack('<6Q',o[:48])
    if not(basis<=tab<basis+gr and 0<gr<1<<24): return None
    x=lies(basis,gr)
    if len(x)!=gr: return None
    p2=struct.unpack_from('<Q',x,tab-basis+8)[0]; b2,y=(0,b'') if basis<=p2<basis+gr else teil2(p2)
    if x!=lies(basis,gr) or lies(p,48)!=o[:48] or (y and lies(b2,65536)!=y[:65536]): return None   # waehrenddessen entladen
    return tab,basis,x,b2,y
def texte(b):
    """allgemein: Zeiger duerfen in beide Teile zeigen"""
    tab,basis,x,b2,y=b; T=[(basis,x),(b2,y)]; R={}
    def bei(p,n):
        for bb,d in T:
            if d and bb<=p<=bb+len(d)-n: return d,p-bb
    for bb,d in T:
        for i in range(0,len(d)-15,8):
            h,z,p=struct.unpack_from('<IIQ',d,i)
            if z or h<65536: continue
            q=bei(p,16)
            if not q: continue
            v,c=struct.unpack_from('<QQ',*q); s=bei(c,1)
            if not 0x7ff0<=v>>32<=0x7fff or not s: continue
            e=s[0].find(b'\0',s[1]); R[h]=s[0][s[1]:e].decode('utf-8','replace')
    return R,struct.unpack_from('<II',x,tab-basis)[1]
if __name__=='__main__':
    import shutil,re
    from verzeichnis import finde                       # sucht das Verzeichnis im laufenden Spiel (einige Minuten)
    S=VODKA+'/scripts/ernte.luau'; LOG=VODKA+'/vise.log'
    W={int(v) for v in re.search(r'HASHES = \{ (.*?) \}',open('ernte.luau',encoding='utf-8').read())[1].split(',')}
    A,N=finde(); D={}; print('Verzeichnis',hex(A),N,flush=True)
    pos=os.path.getsize(LOG); shutil.copy('ernte.luau',S); t=time.time()
    try:
        while time.time()-t<5400 and len(D)<len(W):
            d=lies(A,N*16)
            if len(d)!=N*16: print('Spiel beendet'); break
            for i in range(N):
                p,h,_=struct.unpack_from('<QII',d,i*16)
                if p and h in W and h not in D:
                    b=block(p)
                    if b:
                        R,soll=texte(b)
                        if len(R)>=soll-1: D[h]=b; print(hex(h),len(R),'von',soll,flush=True)
            s=open(LOG,'rb'); s.seek(min(pos,os.path.getsize(LOG)))
            if b'ERNTE Ende' in s.read(): break
            time.sleep(.05)
    finally:
        os.path.exists(S) and os.remove(S)              # Hilfsskript immer wieder entfernen
    pickle.dump({h:texte(b)[0] for h,b in D.items()},open('texte2.pkl','wb')); print('gelesen',len(D),'von',len(W))
