"""Alle russischen Aufnahmen -> Text mit Parakeet v3 (CPU). Abbrechbar, macht weiter. abhoeren_cpu.py <ausgabe.jsonl> [anzahl]"""
import bremse
import sys,io,json,glob,time,os
from concurrent.futures import ProcessPoolExecutor
PROZ,FAD=4,2
from pfade import modell
import subprocess
def spiel(): return 'vodka.exe' in subprocess.run(['tasklist','/FI','IMAGENAME eq vodka.exe','/NH'],capture_output=True,text=True,errors='ignore').stdout.lower()

def start():
    global R,haupt,sf,np; import sherpa_onnx,haupt,soundfile as sf,numpy as np
    d=modell('csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8')+'/'
    R=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+'encoder.int8.onnx',decoder=d+'decoder.int8.onnx',joiner=d+'joiner.int8.onnx',tokens=d+'tokens.txt',num_threads=FAD,model_type='nemo_transducer')
def teil(N):
    S=[];I=[]
    for n in N:
        b=haupt.clip(n)
        if not b: continue
        try: a,sr=sf.read(io.BytesIO(b),dtype='float32')
        except Exception: continue
        a=a if a.ndim==1 else a.mean(1); s=R.create_stream(); s.accept_waveform(sr,np.concatenate([a,np.zeros(sr//3,'f4')])); S.append(s); I.append((n,len(a)/sr))
    if S: R.decode_streams(S)
    return [dict(name=n,sek=round(d,2),ru=s.result.text.strip()) for (n,d),s in zip(I,S)]
if __name__=='__main__':
    from haupt import names
    aus=sys.argv[1]; fertig=set()
    for q in ('ru_a.jsonl','ru_b.jsonl'):
        for z in open(q,encoding='utf-8'):
            try: fertig.add(json.loads(z)['name'])
            except ValueError: pass
    N=[n for n in names[len(names)*65//100:] if n not in fertig]; N=N[:int(sys.argv[2])] if len(sys.argv)>2 else N
    with ProcessPoolExecutor(PROZ,initializer=start) as P,open(aus,'a',encoding='utf-8') as f:
        list(P.map(teil,[[]]*PROZ)); t=time.time(); k=0; ton=0
        for r in P.map(teil,[N[i:i+8] for i in range(0,len(N),8)]):
            for e in r: f.write(json.dumps(e,ensure_ascii=False)+'\n'); ton+=e['sek']
            k+=8
            if k%200==0: f.flush()
            if k%400==0 and spiel(): print('Spiel laeuft, Pause bei',k,flush=True); f.flush(); [x.kill() for x in P._processes.values()]; os._exit(3)
            if k%4000==0: f.flush(); print(k,'von',len(N),'noch',round((time.time()-t)/k*(len(N)-k)/60),'min',flush=True)
    s=time.time()-t; print('fertig',len(N),round(s),'s | Ton',round(ton),'s |',round(ton/s,1),'x Echtzeit')
