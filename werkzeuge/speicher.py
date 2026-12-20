"""Nur lesen: sucht Bytefolgen im Speicher des laufenden Spiels."""
import ctypes as C,ctypes.wintypes as W,subprocess,re,struct,time
k=C.WinDLL('kernel32',use_last_error=True)
class MBI(C.Structure): _fields_=[('Base',C.c_uint64),('AB',C.c_uint64),('AP',W.DWORD),('P',W.WORD),('Size',C.c_uint64),('State',W.DWORD),('Prot',W.DWORD),('Type',W.DWORD)]
k.OpenProcess.restype=W.HANDLE; k.VirtualQueryEx.argtypes=[W.HANDLE,C.c_uint64,C.POINTER(MBI),C.c_size_t]; k.VirtualQueryEx.restype=C.c_size_t
k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_uint64,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
def pid(): return int(re.search(r'"vodka.exe","(\d+)"',subprocess.run(['tasklist','/fi','imagename eq vodka.exe','/fo','csv','/nh'],capture_output=True,text=True).stdout)[1])
H=k.OpenProcess(0x0410,False,pid()); assert H,C.get_last_error()
def lies(a,n):
    b=C.create_string_buffer(n); r=C.c_size_t(); k.ReadProcessMemory(H,a,b,n,C.byref(r)); return b.raw[:r.value]
def bereiche():
    a=0; m=MBI()
    while k.VirtualQueryEx(H,a,C.byref(m),C.sizeof(m)):
        if m.State==0x1000 and not m.Prot&0x101 and m.Prot&0xee: yield m.Base,m.Size
        a=m.Base+m.Size
def suche(muster,grenze=40,teil=64<<20):
    R=re.compile(b'|'.join(re.escape(x) for x in muster)); T={x:[] for x in muster}
    for b,s in bereiche():
        for o in range(0,s,teil):
            d=lies(b+o,min(teil+64,s-o))
            for m in R.finditer(d):
                if m.start()<teil and len(T[m[0]])<grenze: T[m[0]].append(b+o+m.start())
    return T
def joaat(s):
    h=0
    for c in s.lower().encode(): h=(h+c)&0xffffffff; h=(h+(h<<10))&0xffffffff; h^=h>>6
    h=(h+(h<<3))&0xffffffff; h^=h>>11; return (h+(h<<15))&0xffffffff
