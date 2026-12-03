import ctypes as C
from ctypes import wintypes as W
import uuid

class Desktops:
    def __init__(self):
        self.ole=C.WinDLL('ole32')
        self.ole.CoInitializeEx.argtypes=[C.c_void_p,W.DWORD]
        self.ole.CoInitializeEx.restype=C.c_long
        hr=self.ole.CoInitializeEx(None,2)
        if hr<0: raise OSError(f'CoInitializeEx: {hr:#x}')
        self.ptr=C.c_void_p()
        guid=lambda s:(C.c_ubyte*16).from_buffer_copy(uuid.UUID(s).bytes_le)
        cls=guid('aa509086-5ca9-4c25-8f95-589d3c07b48a'); iid=guid('a5cd92ff-29be-454c-8d04-d82879fb3f1b')
        f=self.ole.CoCreateInstance; f.argtypes=[C.c_void_p,C.c_void_p,W.DWORD,C.c_void_p,C.POINTER(C.c_void_p)]; f.restype=C.c_long
        hr=f(C.byref(cls),None,1,C.byref(iid),C.byref(self.ptr))
        if hr<0:
            self.ole.CoUninitialize(); raise OSError(f'VirtualDesktopManager: {hr:#x}')
        vt=C.cast(self.ptr,C.POINTER(C.POINTER(C.c_void_p))).contents
        self.release=C.WINFUNCTYPE(W.ULONG,C.c_void_p)(vt[2])
        self.current=C.WINFUNCTYPE(C.c_long,C.c_void_p,W.HWND,C.POINTER(W.BOOL))(vt[3])
        self.getid=C.WINFUNCTYPE(C.c_long,C.c_void_p,W.HWND,C.c_void_p)(vt[4])
    def id(self,h):
        if not h: return None
        g=(C.c_ubyte*16)()
        if self.getid(self.ptr,h,C.byref(g))<0 or not any(g): return None
        return bytes(g)
    def active(self,h):
        b=W.BOOL()
        return self.current(self.ptr,h,C.byref(b))>=0 and bool(b.value)
    def close(self):
        self.release(self.ptr); self.ole.CoUninitialize()
