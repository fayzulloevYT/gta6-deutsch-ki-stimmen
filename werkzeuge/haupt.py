"""Liest das Sprachpaket der VoiceLayer-Mod: names = alle Aufnahmen, clip(name) = MP3"""
import struct,mmap
from pfade import RUSSISCHES_PAKET
H=RUSSISCHES_PAKET+'/'
def fnv(s):
    h=0xcbf29ce484222325
    for c in s.encode(): h=((h^c)*0x100000001b3)&0xffffffffffffffff
    return h
f=open(H+'gta6-ru.pack','rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
n=struct.unpack_from('<I',m,8)[0]
E={}
for h,o,s,fl in struct.iter_unpack('<QQII',m[16:16+24*n]): E.setdefault(h,[]).append((o,s,fl))
names=[l.split('\t')[0] for l in open(H+'orig_levels.tsv',encoding='utf-8')]
def clip(name):
    for o,s,fl in E.get(fnv(name),[]):
        if s and not fl&2: return m[o:o+s]
