"""Stimmabdruck (CAM++) und Tonhoehe je Satz aus den russischen Aufnahmen -> stimmen.npz"""
import bremse,os,sys,io,time,numpy as np,onnxruntime as ort,soundfile as sf,torch,torchaudio
from concurrent.futures import ProcessPoolExecutor
from pfade import modell
S=None
def start():
    global S,haupt; import haupt
    torch.set_num_threads(1); o=ort.SessionOptions(); o.intra_op_num_threads=1; o.inter_op_num_threads=1
    S=ort.InferenceSession(modell('FunAudioLLM/Fun-CosyVoice3-0.5B-2512','campplus.onnx')+'/campplus.onnx',o,providers=['CPUExecutionProvider'])
def eins(n):
    try:
        b=haupt.clip(n)
        if not b: return n,None,0,0
        a,sr=sf.read(io.BytesIO(b),dtype='float32'); a=a if a.ndim==1 else a.mean(1); sek=len(a)/sr
        x=torchaudio.functional.resample(torch.from_numpy(a),sr,16000)[:16000*10]
        if len(x)<4800: return n,None,0,sek
        f=torchaudio.compliance.kaldi.fbank(x[None],num_mel_bins=80,dither=0,sample_frequency=16000); f=f-f.mean(0,keepdim=True)
        e=S.run(None,{S.get_inputs()[0].name:f[None].numpy()})[0].ravel()
        y=x.numpy(); p=[]   # Tonhoehe: Autokorrelation je 64 ms, nur stimmhafte lautere Fenster
        laut=np.sqrt((y**2).mean())
        for i in range(0,len(y)-1024,800):
            w=y[i:i+1024]
            if np.sqrt((w**2).mean())<laut: continue
            w=(w-w.mean())*np.hanning(1024); r=np.fft.irfft(abs(np.fft.rfft(w,2048))**2); k=40+r[40:267].argmax()
            if r[k]>.5*r[0]: p.append(16000/k)
        return n,e.astype('float32'),float(np.median(p)) if p else 0,sek
    except Exception as ex: return n,None,-1,0
if __name__=='__main__':
    import haupt
    N=haupt.names[:int(sys.argv[1])] if len(sys.argv)>1 else haupt.names
    t=time.time(); R=[]
    with ProcessPoolExecutor(max(1,os.cpu_count()*3//4),initializer=start) as p:
        for i,r in enumerate(p.map(eins,N,chunksize=64)):
            R.append(r)
            if i%10000==9999: print(i+1,round(time.time()-t),'s',flush=True)
    g=[r for r in R if r[1] is not None]
    np.savez(sys.argv[2] if len(sys.argv)>2 else 'stimmen.npz',name=[r[0] for r in g],e=np.stack([r[1] for r in g]),f0=[r[2] for r in g],sek=[r[3] for r in g])
    print(len(N),'Namen,',len(g),'Abdruecke,',sum(r[2]==-1 for r in R),'Fehler,',round(time.time()-t),'s')
