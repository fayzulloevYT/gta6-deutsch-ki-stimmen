import sys; sys.path.insert(0,'.')
import numpy as np,runde
sr=48000; ton=lambda s:(.3*np.sin(np.arange(int(s*sr))*.05)).astype('f4'); st=lambda s:np.zeros(int(s*sr),'f4')
satz=np.concatenate([st(.5),ton(1),st(.2),ton(1),st(.6)]); L=lambda z:(lambda r:len(r[0])/sr/r[1])(runde.einpassen(satz,sr,z))
assert abs(L(2.2)-2.2)<.1; assert abs(L(2.9)-2.9)<.1; assert abs(L(1.8)-1.8)<.1; assert L(9)<3.6; assert L(1)<1.95
assert runde.einpassen(st(1),sr,1)[0] is None; assert runde.einpassen(satz,sr,None)[0] is not None
w=runde.einpassen(satz,sr,2.2)[0]; assert abs(w[0])<1e-3 and abs(w[-1])<1e-3
assert runde.gut(1,True,'Danke dir sehr.',1,True) and not runde.gut(3,True,'Das ist ein etwas laengerer Satz hier.',1,True)
b,d=runde.mp3(satz,sr,2.2); assert len(b)>5000; print('alles ok',round(d,2))
