"""Alle russischen Aufnahmen -> Text, viele gleichzeitig. Abbrechbar, macht weiter. abhoeren_gpu.py <ausgabe.jsonl>"""
import bremse
import sys,io,json,glob,time,os,numpy as np,av
from concurrent.futures import ThreadPoolExecutor
from faster_whisper import WhisperModel,decode_audio
from faster_whisper.tokenizer import Tokenizer
from haupt import names,clip
from pfade import modell
import torch
import subprocess
def spiel(): return 'vodka.exe' in subprocess.run(['tasklist','/FI','IMAGENAME eq vodka.exe','/NH'],capture_output=True,text=True,errors='ignore').stdout.lower()
B=32; FEN=float(os.environ.get('FEN','10')); p=modell('Systran/faster-whisper-large-v3')
m=WhisperModel(p,device='cuda',compute_type='int8_float16'); tk=Tokenizer(m.hf_tokenizer,True,task='transcribe',language='ru'); prompt=list(tk.sot_sequence)+[tk.no_timestamps]
aus=sys.argv[1]; fertig=set()
for q in ('ru_a.jsonl','ru_b.jsonl'):
    for z in open(q,encoding='utf-8'):
        try: fertig.add(json.loads(z)['name'])
        except ValueError: pass
N=[n for n in names[:len(names)*65//100] if n not in fertig]
L=np.load('stimmen.npz'); L=dict(zip(L['name'].tolist(),L['sek'].tolist())); N.sort(key=lambda n:L.get(n,0))
def lade(n):
    b=clip(n)
    if not b: return None
    try:
        a=decode_audio(io.BytesIO(b),16000); s=len(a)/16000; a=a[:480000]; return n,s,a
    except Exception: return n,0,None
F=torch.from_numpy(np.asarray(m.feature_extractor.mel_filters,'f4')).cuda(); H=torch.hann_window(400).cuda()
def fuell(A):
    L=min(480000,max(int(FEN*16000),max(map(len,A))+16000)); L=-(-L//32000)*32000; X=np.zeros((len(A),L),'f4')
    for i,a in enumerate(A): X[i,:min(L,len(a))]=a[:L]
    return X
@torch.inference_mode()
def mel(X):   # wie FeatureExtractor, aber auf der Grafikkarte
    S=torch.stft(torch.from_numpy(X).cuda(),400,160,window=H,return_complex=True)[...,:-1].abs()**2
    L=(F@S).clamp(min=1e-10).log10(); L=torch.maximum(L,L.amax((1,2),keepdim=True)-8); return ((L+4)/4).cpu().numpy()
print("geladen",flush=True); t=time.time(); k=0
with ThreadPoolExecutor(4) as P,open(aus,'a',encoding='utf-8') as f:
    teile=[N[i:i+B] for i in range(0,len(N),B)]; offen=[]; i=0
    while i<len(teile) or offen:
        while i<len(teile) and len(offen)<4: offen.append([P.submit(lade,n) for n in teile[i]]); i+=1
        D=[r for x in offen.pop(0) if (r:=x.result())]; g=[d for d in D if d[2] is not None]
        if g:
            R=m.model.generate(m.encode(mel(fuell([d[2] for d in g]))),[prompt]*len(g),beam_size=1,max_length=224,return_no_speech_prob=True)
            for (n,s,_),r in zip(g,R): f.write(json.dumps(dict(name=n,sek=round(s,2),ru=tk.decode(r.sequences_ids[0]).strip(),still=round(r.no_speech_prob,2)),ensure_ascii=False)+'\n')
        k+=len(teile[0]) ; f.flush()
        if k//640!=(k-len(teile[0]))//640 and spiel(): print('Spiel laeuft, Pause bei',k,flush=True); f.close(); os._exit(3)
        if k//3200!=(k-len(teile[0]))//3200: print(k,'von',len(N),'noch',round((time.time()-t)/k*(len(N)-k)/60),'min',flush=True)
print('fertig',k,round(time.time()-t),'s')
