"""Alle gesprochenen Saetze mit Whisper abhoeren und mit dem Text vergleichen. hoerpruefung.py <auftrag.jsonl> <ausgabeordner> [nur] ; nur = bloss neu gesprochene"""
import bremse,sys,io,json,re,difflib,collections,numpy as np
from faster_whisper import WhisperModel,decode_audio
from faster_whisper.tokenizer import Tokenizer
from pfade import modell
A={(e:=json.loads(z))['name']:e for z in open(sys.argv[1],encoding='utf-8')}; J=[json.loads(z) for z in open(sys.argv[2]+'/saetze.jsonl',encoding='utf-8')]; ALT={r[1]:r for r in json.load(open(sys.argv[2]+'/pruefung.json',encoding='utf-8'))} if len(sys.argv)>3 else {}; NUR={z['name'] for z,_ in json.load(open(sys.argv[2]+'/alt.json'))} if ALT else set(); ALLE=J; J=[e for e in J if not ALT or e['name'] in NUR or e['name'] not in ALT]; f=open(sys.argv[2]+'/saetze.bin','rb')
m=WhisperModel(modell('Systran/faster-whisper-large-v3'),device='cuda',compute_type='int8_float16'); tk=Tokenizer(m.hf_tokenizer,True,task='transcribe',language='de'); p=list(tk.sot_sequence)+[tk.no_timestamps]
B=8     # kleine Portionen, damit ein zweites Programm daneben Platz auf der Grafikkarte hat
nrm=lambda s:re.sub(r'[^a-zäöü ]','',s.lower().replace('ß','ss').replace("'",'')).strip(); R=[]
for i in range(0,len(J),B):
    X=[]
    for e in J[i:i+B]:
        f.seek(e['o']); a=decode_audio(io.BytesIO(f.read(e['n'])),16000)[:480000]; x=np.zeros(480000,'f4'); x[:len(a)]=a; X.append(m.feature_extractor(x,padding=0)[:,:3000].astype('f4'))
    for e,r in zip(J[i:i+B],m.model.generate(m.encode(np.stack(X)),[p]*len(X),beam_size=1,max_length=224)):
        h=tk.decode(r.sequences_ids[0]).strip(); t=A[e['name']]['text']; R.append((difflib.SequenceMatcher(None,nrm(h),nrm(t)).ratio(),e['name'],A[e['name']]['fig'],t,h,e['sek'],e['ziel']))
n={r[1] for r in R}; R+=[tuple(r) for k,r in ALT.items() if k not in n and k in {e['name'] for e in ALLE}]; json.dump(R,open(sys.argv[2]+'/pruefung.json','w',encoding='utf-8'),ensure_ascii=False); R.sort(); q=np.array([r[0] for r in R]); print('Saetze',len(R),'von',len(A),'| Schnitt',q.mean().round(3),'| unter 0.6:',int((q<.6).sum()),'| unter 0.8:',int((q<.8).sum()))
v=np.array([r[5]/r[6] for r in R if r[6]]); print('Laenge deutsch/Original Mitte',np.median(v).round(2),'ueber 1.5:',int((v>1.5).sum()))
G=collections.defaultdict(list); [G[r[2]].append(r[0]) for r in R]; print({k:(len(v),round(float(np.mean(v)),2)) for k,v in sorted(G.items(),key=lambda x:-len(x[1]))[:10]})
print('fehlen',[ (n[11:],A[n]['text'][:40]) for n in A if n not in {r[1] for r in R}][:20]); [print(round(r[0],2),r[1][11:],r[2],'|',r[3][:60],'|',r[4][:60]) for r in R[:22]]
