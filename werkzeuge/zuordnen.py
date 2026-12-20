"""Deutsche Gespraeche (in Reihenfolge) den Aufnahmen (in Code-Reihenfolge) zuordnen: Bedeutung ru<->de + Reihenfolge + Laenge."""
import re,numpy as np,torch
from nummern import gespraeche
from pfade import modell
_M=None
def _lade():
    global _M
    from transformers import AutoTokenizer,AutoModelForSeq2SeqLM
    d=modell('facebook/nllb-200-distilled-600M')
    _M=(AutoTokenizer.from_pretrained(d),AutoModelForSeq2SeqLM.from_pretrained(d,torch_dtype=torch.float16).get_encoder().cuda().eval())
@torch.inference_mode()
def vek(T,sprache):
    if _M is None: _lade()
    tk,m=_M; tk.src_lang=sprache; o=sorted(range(len(T)),key=lambda i:len(T[i])); E=np.zeros((len(T),1024),'f4')
    for a in range(0,len(o),128):
        k=o[a:a+128]; x=tk([T[i] or '.' for i in k],return_tensors='pt',padding=True,truncation=True,max_length=200).to('cuda'); h=m(**x).last_hidden_state.float(); w=x.attention_mask.clone()
        w[x.input_ids==tk.convert_tokens_to_ids(sprache)]=0; w[x.input_ids==tk.eos_token_id]=0; w=w[...,None]; E[k]=((h*w).sum(1)/w.sum(1).clamp(min=1)).cpu().numpy()
    return E
def sauber(t):
    """Untertitel -> sprechbarer Text (leer = nur Geraeusch)"""
    t=re.sub(r'~tone~.*?~tone~','',t); t=re.sub(r'\[[^\]]*\]','',t); t=re.sub(r'~[^~]*~',' ',t); t=t.replace('\xa0',' ').replace('*','')
    return re.sub(r'\s+([.,!?])',r'\1',re.sub(r'\s+',' ',t)).strip()
def teile(t): return [x for x in re.split(r'~n~\s*~m~',t)]
def norm(E,mu): E=E-mu; return E/(np.linalg.norm(E,axis=1,keepdims=True)+1e-6)
def gruppe(B,audio,ru,sek,mu=None):
    """B {hash:text}, audio sortierte Namen, ru {name:text}, sek {name:s} -> [(name,text,aehnl,gespraech,zeile)]"""
    G,_=gespraeche(B,fmt=('{}',),start=(1,),mind=1); Z=[]
    for g,(L,_,_,_,k) in enumerate(G):
        for i,h in enumerate(k):
            for x in teile(B[h]): Z.append((g,i,sauber(x)))
    T=[z[2] for z in Z]; R=[ru.get(a,'') for a in audio]
    Et=vek(T,'deu_Latn'); Er=vek(R,'rus_Cyrl'); mt,mr=mu or (Et.mean(0),Er.mean(0)); S=norm(Et,mt)@norm(Er,mr).T
    lt=np.array([max(.5,len(t)/15) for t in T]); la=np.array([sek.get(a,1) for a in audio]); S=S-.12*abs(np.log(lt[:,None]/np.maximum(la,.3)[None])).clip(0,2)
    S[[i for i,t in enumerate(T) if not t]]=.05
    S=S-.22   # Schwelle: schlechtere Paare kosten
    frei=np.ones(len(audio),bool); offen=set(range(len(G))); idx={g:[i for i,z in enumerate(Z) if z[0]==g] for g in offen}; aus=[]
    def bester(g):
        I=idx[g]; n,m=len(I),len(audio); s=np.where(frei[None],S[I],-9)
        D=np.zeros((n+1,m+1)); V=np.zeros((n+1,m+1),'i1'); J=.12*np.arange(m+1)
        for i in range(1,n+1):   # Luecken in der Zeile ueber laufendes Maximum statt Schleife
            x=D[i-1,:-1]+s[i-1]; y=D[i-1,1:]-.12; e=np.maximum(np.maximum(x,y),0); v=np.where(x>=e,0,np.where(y>=e,1,3))
            e=np.r_[0,e]; k=np.maximum.accumulate(e+J)-J; D[i]=np.maximum(k,0); V[i,1:]=np.where(k[1:]>e[1:]+1e-9,2,v)
        i,j=np.unravel_index(D.argmax(),D.shape); p=[]; e=D[i,j]
        while i and j and V[i,j]!=3:
            v=V[i,j]
            if v==0: p.append((I[i-1],j-1)); i-=1;j-=1
            elif v==1: i-=1
            else: j-=1
        return e,p
    haupt=dict(idx)
    for runde in range(4):      # Reste eines Gespraechs (Aufnahmen liegen manchmal an zwei Stellen) noch einmal suchen
        stand={g:bester(g) for g in offen}; vorher=len(aus); da=set()
        while offen:
            g=max(offen,key=lambda x:stand[x][0]); e,p=stand[g]
            if e<=(.12 if runde else 0): break      # Reste brauchen einen deutlichen Treffer
            if any(not frei[j] for _,j in p): stand[g]=bester(g); continue
            offen.discard(g)
            for i,j in p: frei[j]=False; da.add(i); aus.append((audio[j],T[i],float(S[i,j]+.22),Z[i][0],Z[i][1],e/len(p),i))
        if len(aus)==vorher: break
        aus+=luecken(aus,haupt,T,audio,frei,la,lt,Z,S,False)
        weg={x[6] for x in aus}; idx={}; n=0
        for I in haupt.values():
            teil=[]
            for i in I+[-1]:
                if i>=0 and i not in weg: teil.append(i)
                elif teil: idx[n]=teil; n+=1; teil=[]
        offen=set(idx)
    idx=haupt
    aus+=luecken(aus,idx,T,audio,frei,la,lt,Z,S)
    return sorted(aus),Z,G
def zahl(n):
    """BIL_AAEK_03 -> (BIL, laufende Nummer des Codes, Nummer)"""
    p,c,u=n.rsplit('_',2); v=0
    for x in c: v=v*26+ord(x)-65
    return p,v,int(u) if u.isdigit() else 0
def nachbar(a,b):
    a,b=zahl(a),zahl(b); return a[0]==b[0] and ((b[1]==a[1]+1) or (b[1]==a[1] and b[2]==a[2]+1))
def luecken(aus,idx,T,audio,frei,la,lt,Z,S,rand=True):
    """Zwischen zwei sicheren Paaren gleich viele Zeilen wie freie Aufnahmen -> gehoeren zusammen. Am Rand nur direkt anschliessend und mit passender Laenge."""
    pos={a:j for j,a in enumerate(audio)}; neu=[]
    for g,I in idx.items():
        hier=[(I.index(x[6]),pos[x[0]]) for x in aus if x[3]==g]
        if len(hier)<2: continue
        hier.sort(); passt=lambda i,j,w:frei[j] and T[I[i]] and abs(np.log(lt[I[i]]/max(la[j],.3)))<w
        def setze(i,j): frei[j]=False; neu.append((audio[j],T[I[i]],float(S[I[i],j]+.22),g,Z[I[i]][1],-1.,I[i]))
        belegt={i for i,_ in hier}
        for (i1,j1),(i2,j2) in zip(hier,hier[1:]):
            if i2-i1==j2-j1>1 and all(nachbar(audio[j],audio[j+1]) for j in range(j1,j2)):
                for k in range(1,i2-i1):
                    if passt(i1+k,j1+k,1.1): setze(i1+k,j1+k)
        for (i,j),r in ((hier[0],-1),(hier[-1],1)) if rand else ():
            while 0<=i+r<len(I) and i+r not in belegt and 0<=j+r<len(audio) and nachbar(*((audio[j],audio[j+r]) if r>0 else (audio[j+r],audio[j]))) and passt(i+r,j+r,.6): i+=r;j+=r;setze(i,j)
    return neu
