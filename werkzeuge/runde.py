"""Spricht alle Saetze aus einer Liste und baut daraus das deutsche Paket. Jederzeit abbrechbar, macht beim naechsten Start weiter.
   runde.py <auftrag.jsonl> <stimmenordner> <ausgabeordner>      Auftrag je Zeile: {"name","text","fig","sek"}
   fertig wird: saetze.bin + saetze.jsonl (Zwischenstand), gta6-de.pack (am Ende)"""
import bremse,sys,os,json,struct,subprocess,time
from concurrent.futures import ThreadPoolExecutor
STAPEL=128      # Saetze gleichzeitig; 16 GB Grafikspeicher, bei weniger kleiner stellen
def fnv(s):
    h=0xcbf29ce484222325
    for c in s.encode(): h=((h^c)*0x100000001b3)&0xffffffffffffffff
    return h
def stil(t): return 'shouting, emotional' if t.count('!')>1 else 'excited, lively' if '!' in t else 'natural conversation'
def lade(p):
    if not os.path.exists(p): return {}
    d={}
    for z in open(p,encoding='utf-8'):
        try: e=json.loads(z); d[e['name']]=e
        except ValueError: pass   # halbe letzte Zeile nach Abbruch
    return d
def einpassen(w,sr,ziel):
    """Stille am Rand weg, weich ein- und ausblenden, Laenge ans Original angleichen. -> (Welle, Tempo, Laenge davor)"""
    import numpy as np
    leise=max(.006,abs(w).max()*.01); laut=np.flatnonzero(abs(w)>leise)
    if len(laut)<sr*.08: return None,1.,0
    w=w[max(0,laut[0]-sr//25):laut[-1]+sr//7].copy(); d=len(w)/sr; e,a=sr//100,min(sr//12,len(w)//4)
    w[:e]*=np.linspace(0,1,e); w[-a:]*=np.linspace(1,0,a)
    if not ziel: return w,1.,d
    t=min(1.3,max(.85,d/ziel)); fehlt=int((ziel*t-d)*sr)
    if fehlt>sr*.15:      # immer noch zu kurz: vorhandene Pausen im Satz verlaengern, je hoechstens 0.6 s
        laut=np.flatnonzero(abs(w)>leise); g=np.diff(laut); p=np.flatnonzero(g>sr*.12)
        if len(p):
            je=min(fehlt//len(p),int(sr*.6)); w=np.insert(w,np.repeat(laut[p]+g[p]//2,je),0.)
    return w,t,d
def mp3(w,sr,ziel):
    """eingepasst, feste Lautstaerke (kein Pumpen innerhalb des Satzes), 24 kHz MP3 -> (bytes, Laenge vor dem Tempo)"""
    import numpy as np
    w,t,d=einpassen(w,sr,ziel)
    if w is None: return None,0
    s=w[abs(w)>abs(w).max()*.05]; w=w*(10**(-16/20)/np.sqrt((s**2).mean()))
    r=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-af',f'atempo={t:.3f},alimiter=limit=0.84:level=0','-ar','24000','-ac','1','-b:a','64k','-f','mp3','-'],input=w.astype('<f4').tobytes(),capture_output=True,check=True)
    return r.stdout,d
def gut(d,sauber,text,ziel,streng=False):
    soll=max(.35,len(text)/16)            # deutsch: rund 16 Zeichen je Sekunde
    if streng and ziel and d/1.3>ziel*1.15+.3: return False   # redet noch, wenn die Szene weiter ist
    return sauber and .35*soll<d<max(2.6*soll,min(1.6,max(1.0,1.5*(ziel or 1))))
def packen(ordner,aus):
    E=sorted((fnv(n),e) for n,e in lade(ordner+'/saetze.jsonl').items()); assert len({h for h,_ in E})==len(E)
    pos=16+24*len(E); tmp=aus+'.neu'
    with open(ordner+'/saetze.bin','rb') as q,open(tmp,'wb') as z:
        z.write(b'GTA6VP01'+struct.pack('<II',len(E),0))
        for h,e in E: z.write(struct.pack('<QQII',h,pos,e['n'],e.get('flags',0))); pos+=e['n']
        for h,e in E: q.seek(e['o']); z.write(q.read(e['n']))
    assert os.path.getsize(tmp)==pos; os.replace(tmp,aus); return len(E)
def main(auftrag,stimmen,ordner):
    import torch; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from stapel import sprich,VoxCPM; from pfade import modell
    os.makedirs(ordner,exist_ok=True); fertig=lade(ordner+'/saetze.jsonl')
    A=[a for a in lade(auftrag).values() if a['name'] not in fertig and a['text'].strip()]
    A.sort(key=lambda a:(a.get('rang',0),len(a['text'])//12)); print(len(fertig),'schon fertig,',len(A),'offen',flush=True)
    if A:
        T=VoxCPM(modell('openbmb/VoxCPM2'),enable_denoiser=False,optimize=False).tts_model; sr=T.sample_rate; R={}
        def ref(f):
            if f not in R: R[f]=T.build_prompt_cache(reference_wav_path=f'{stimmen}/{f}.wav')['ref_audio_feat']
            return R[f]
        t0=time.time(); neu=0; schlecht={}
        with ThreadPoolExecutor(8) as P,open(ordner+'/saetze.bin','ab') as B,open(ordner+'/saetze.jsonl','a',encoding='utf-8') as J:
            while A:
                n=max(24,min(STAPEL,6000//max(len(a['text']) for a in A[:STAPEL]))); k,A=A[:n],A[n:]   # lange Saetze: kleinere Stapel, sonst reicht der Grafikspeicher nicht
                W,ok=sprich(T,[f'({stil(a["text"])}){a["text"]}' for a in k],[ref(a['fig']) for a in k],nach=2)
                for a,s,(b,d) in zip(k,ok,P.map(lambda x:mp3(x[0].numpy(),sr,x[1].get('sek')),zip(W,k))):
                    if b is None or not gut(d,s,a['text'],a.get('sek'),schlecht.get(a['name'],0)<2):
                        schlecht[a['name']]=schlecht.get(a['name'],0)+1
                        if schlecht[a['name']]<3: A.append(a)   # zweiter und dritter Versuch, danach bleibt der Satz Englisch
                        continue
                    o=B.seek(0,2); B.write(b); B.flush()
                    J.write(json.dumps(dict(name=a['name'],o=o,n=len(b),sek=round(d,2),ziel=a.get('sek')),ensure_ascii=False)+'\n'); neu+=1
                J.flush()
                if neu//2000!=(neu-len(k))//2000: s=time.time()-t0; print(neu,'fertig,',len(A),'offen, noch',round(s/max(1,neu)*len(A)/60),'min',flush=True)
        print('neu',neu,'| bleibt Englisch:',sum(v>=3 for v in schlecht.values()),'|',round(time.time()-t0),'s',flush=True)
    print('Paket mit',packen(ordner,ordner+'/gta6-de.pack'),'Saetzen')
if __name__=='__main__': main(*sys.argv[1:4])
