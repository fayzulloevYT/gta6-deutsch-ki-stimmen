"""Import genuegt: dieses Programm und seine Kinder duerfen nur drei Viertel der Kerne nutzen, mit niedrigem Vorrang."""
import ctypes,os
k=ctypes.WinDLL('kernel32',use_last_error=True); k.GetCurrentProcess.restype=ctypes.c_void_p
k.SetProcessAffinityMask.argtypes=[ctypes.c_void_p,ctypes.c_size_t]; k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
assert k.SetProcessAffinityMask(k.GetCurrentProcess(),(1<<max(1,os.cpu_count()*3//4))-1),ctypes.get_last_error()
k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
