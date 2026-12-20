"""Eigene deutsche Stimmen entwerfen (keine Nachahmung echter Personen) -> stimmen/<id>.wav + stimmen/liste.json"""
import bremse
import json,os,numpy as np,torch,soundfile as sf,librosa
from stapel import sprich,VoxCPM
from pfade import modell
os.makedirs("stimmen",exist_ok=True)
TEXT='Also gut, hör mir zu. Wir haben nicht viel Zeit, aber wenn wir zusammenhalten, kriegen wir das schon irgendwie hin.'
ALT=['in his early twenties','in his early thirties','in his mid forties','in his late fifties','in his seventies']
MK=['deep, rough, slightly hoarse voice','bright, energetic voice','warm, full baritone voice','thin, nasal voice','smooth, confident voice','gravelly smoker voice','soft, calm voice','loud, booming voice']
WK=['clear, confident, slightly low voice','bright, lively voice','warm, full voice','raspy smoker voice','soft, gentle voice','sharp, nasal voice','dry, sarcastic voice']
P=[(f'm{i:02d}',f'A man {ALT[a]} with a {MK[k]}') for i,(a,k) in enumerate([(a,k) for a in range(5) for k in range(8) if (a+k)%2==0 or a in(1,2)])]
P+=[(f'w{i:02d}',f'A woman {ALT[a].replace("his","her")} with a {WK[k]}') for i,(a,k) in enumerate([(a,k) for a in range(5) for k in range(7) if (a+k)%2==0 or a in(0,1)])]
P+=[(f'lucia{i}','A woman in her late twenties with a '+x) for i,x in enumerate(['warm, slightly raspy low voice, confident and street-smart','clear, grounded, medium-low voice, self-assured and cool','velvety, husky voice, tough but warm','firm, natural voice, direct and quick-witted'])]
P+=[('jason','A man in his early thirties with a deep, rough, slightly hoarse voice, calm and laconic'),('mattia','A young man in his late twenties with a bright, energetic, slightly high voice, very emotional and frantic')]
MODELL=modell('openbmb/VoxCPM2')
T=VoxCPM(MODELL,enable_denoiser=False,optimize=False).tts_model; sr=T.sample_rate; torch.manual_seed(7); J=[(i,b) for i,b in P for _ in range(4)]; K={}
def hoehe(w):
    f0=librosa.yin(w,fmin=60,fmax=400,sr=sr,frame_length=4096); r=librosa.feature.rms(y=w,frame_length=4096)[0][:len(f0)]; f0=f0[:len(r)][r>r.max()*.25]; return float(np.median(f0))
for n in range(0,len(J),32):
    k=J[n:n+32]; W,ok=sprich(T,[f'({b}){TEXT}' for _,b in k],[None]*len(k))
    for (i,b),w,o in zip(k,W,ok):
        w=librosa.effects.trim(w.numpy(),top_db=35)[0]; s=len(w)/sr; hz=hoehe(w); g=o and 5<s<11 and (70<hz<175 if i[0] in 'mj' else 155<hz<300); K.setdefault(i,[]).append((g,w,hz,s,b))
    print(n+len(k),'von',len(J),flush=True)
L={}
for i,v in K.items():
    q=[x for x in v if x[0]] or v; m=np.median([x[3] for x in q]); g,w,hz,s,b=min(q,key=lambda x:abs(x[3]-m)); sf.write(f'stimmen/{i}.wav',w/abs(w).max()*.8,sr); L[i]=dict(text=b,hz=round(hz),sek=round(s,1),ok=bool(g),brauchbar=sum(x[0] for x in v)); print(i,L[i])
json.dump(L,open('stimmen/liste.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
