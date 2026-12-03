import ctypes as C
from ctypes import wintypes as W
import json, sys, logging
from pathlib import Path
from layout import neighbor
from desktop import Desktops
from state import Workspace
from border import ActiveBorder

ROOT=Path(__file__).resolve().parent

def main():
    if sys.platform!='win32': raise RuntimeError('Windows nativo necessario')
    u=C.WinDLL('user32',use_last_error=True); k=C.WinDLL('kernel32',use_last_error=True); d=C.WinDLL('dwmapi')
    def api(lib,name,ret,args):
        f=getattr(lib,name); f.restype=ret; f.argtypes=args; return f
    H=W.HWND; I=C.c_int; B=W.BOOL; P=C.POINTER
    try: api(u,'SetProcessDpiAwarenessContext',B,[C.c_void_p])(C.c_void_p(-4))
    except AttributeError: pass
    mutex=api(k,'CreateMutexW',W.HANDLE,[C.c_void_p,B,W.LPCWSTR])(None,False,'Local\\PythonTilingWM')
    if not mutex or C.get_last_error()==183: raise RuntimeError('Outra instancia ativa ou mutex indisponivel')
    cfg=json.loads((ROOT/'config.json').read_text(encoding='utf-8'))
    gap=int(cfg['inner_gap']); outer=int(cfg['outer_gap']); poll=int(cfg['poll_ms']); axis=cfg['default_split']
    if min(gap,outer)<0 or poll<100 or axis not in ('horizontal','vertical'): raise ValueError('Configuracao invalida')
    enumcb=C.WINFUNCTYPE(B,H,W.LPARAM)
    enum=api(u,'EnumWindows',B,[enumcb,W.LPARAM]); visible=api(u,'IsWindowVisible',B,[H]); iconic=api(u,'IsIconic',B,[H]); zoomed=api(u,'IsZoomed',B,[H]); exists=api(u,'IsWindow',B,[H]); fg=api(u,'GetForegroundWindow',H,[])
    getlong=api(u,'GetWindowLongW',C.c_long,[H,I]); owner=api(u,'GetWindow',H,[H,W.UINT]); titlelen=api(u,'GetWindowTextLengthW',I,[H]); classname=api(u,'GetClassNameW',I,[H,W.LPWSTR,I]); rect=api(u,'GetWindowRect',B,[H,P(W.RECT)])
    monitor=api(u,'MonitorFromWindow',W.HANDLE,[H,W.DWORD]); primary=api(u,'MonitorFromPoint',W.HANDLE,[W.POINT,W.DWORD])(W.POINT(0,0),1)
    class MI(C.Structure): _fields_=[('cbSize',W.DWORD),('rcMonitor',W.RECT),('rcWork',W.RECT),('dwFlags',W.DWORD)]
    info=api(u,'GetMonitorInfoW',B,[W.HANDLE,P(MI)]); pos=api(u,'SetWindowPos',B,[H,H,I,I,I,I,W.UINT]); focus=api(u,'SetForegroundWindow',B,[H]); cloak=api(d,'DwmGetWindowAttribute',C.c_long,[H,W.DWORD,C.c_void_p,W.DWORD])
    register=api(u,'RegisterHotKey',B,[H,I,W.UINT,W.UINT]); unregister=api(u,'UnregisterHotKey',B,[H,I]); timer=api(u,'SetTimer',C.c_size_t,[H,C.c_size_t,W.UINT,C.c_void_p]); kill=api(u,'KillTimer',B,[H,C.c_size_t]); getmsg=api(u,'GetMessageW',I,[P(W.MSG),H,W.UINT,W.UINT]); show=api(u,'ShowWindow',B,[H,I])
    border=ActiveBorder(cfg.get('active_border', {}))
    desktops=Desktops()
    spaces={}; floating=set(); original={}; enabled=True; registered={}; tid=0
    def eligible(h):
        if not visible(h) or iconic(h) or zoomed(h) or not titlelen(h) or monitor(h,2)!=primary: return False
        style=getlong(h,-16); ex=getlong(h,-20)
        if not style&0x40000 or ex&0x80 or owner(h,4): return False
        name=C.create_unicode_buffer(256); classname(h,name,256)
        if name.value in cfg['exclude_classes']: return False
        val=W.DWORD(); return not (cloak(h,14,C.byref(val),4)==0 and val.value)
    def getrect(h):
        r=W.RECT(); return (r.left,r.top,r.right-r.left,r.bottom-r.top) if rect(h,C.byref(r)) else None
    def restore(h):
        r=original.pop(h,None)
        if r and exists(h) and not iconic(h) and not zoomed(h): pos(h,None,*r,0x14)
    def restore_all():
        for h in list(original): restore(h)
    def refresh():
        if not enabled:
            border.clear()
            return
        foreground=fg()
        border.update(foreground if foreground and eligible(foreground) and desktops.active(foreground) else None)
        found=[]
        @enumcb
        def collect(h,_):
            if eligible(h) and desktops.active(h):
                key=desktops.id(h)
                if key: found.append((h,key))
            return True
        enum(collect,0)
        floating.intersection_update(h for h in floating.copy() if exists(h))
        # Never remove a window just because its desktop is hidden.
        for key, ws in spaces.items():
            for h in [n.hwnd for n in ws.tree.leaves()] if ws.tree else []:
                actual=desktops.id(h) if exists(h) else None
                if not exists(h) or h in floating or (actual and actual!=key):
                    ws.remove(h)
                    if not exists(h): original.pop(h,None)
        groups={}
        for h,key in found:
            if h not in floating: groups.setdefault(key,[]).append(h)
        foreground=fg()
        active_key=desktops.id(foreground) if foreground and desktops.active(foreground) else None
        # During desktop animations, avoid processing mixed desktop snapshots.
        if len(groups)>1 or (active_key in spaces and groups and active_key not in groups): return
        for key, handles in groups.items():
            ws=spaces.setdefault(key,Workspace())
            old={n.hwnd for n in ws.tree.leaves()} if ws.tree else set()
            for h in handles:
                if h in old: continue
                r=getrect(h)
                if not r: continue
                original.setdefault(h,r)
                ws.add(h,axis)
            if foreground in handles: ws.last_focus=foreground
            mi=MI(); mi.cbSize=C.sizeof(mi)
            if not info(primary,C.byref(mi)) or not ws.tree: continue
            r=mi.rcWork
            new=ws.tree.rectangles((r.left+outer,r.top+outer,max(1,r.right-r.left-2*outer),max(1,r.bottom-r.top-2*outer)),gap)
            if ws.dirty or new!=ws.rectangles:
                ws.rectangles=new
                for h,r in new.items():
                    if h in handles and desktops.active(h) and desktops.id(h)==key:
                        if not pos(h,None,*r,0x14): logging.warning('SetWindowPos falhou: %s',h)
                ws.dirty=False
    def command(cmd):
        nonlocal enabled
        parts=cmd.split(); action=parts[0]; h=fg()
        if action=='quit': return False
        if action=='toggle':
            enabled=not enabled
            if not enabled: restore_all(); spaces.clear()
            refresh(); return True
        if not enabled: return True
        refresh()
        key=desktops.id(h) if h and desktops.active(h) else None
        if not key: return True
        ws=spaces.setdefault(key,Workspace())
        tree=ws.tree; rectangles=ws.rectangles
        if action=='split':
            ws.arm(parts[1],h if h in rectangles else ws.last_focus)
            return True
        elif action=='floating':
            if h in floating: floating.remove(h)
            elif h in rectangles: floating.add(h); restore(h)
            ws.dirty=True
        elif action in ('focus','move') and tree:
            target=neighbor(rectangles,h,parts[1])
            if target and desktops.active(target) and eligible(target):
                if action=='focus':
                    if not focus(target): logging.warning('Windows recusou foco')
                else:
                    a,b=[next(n for n in tree.leaves() if n.hwnd==v) for v in (h,target)]; a.hwnd,b.hwnd=b.hwnd,a.hwnd; ws.dirty=True
        elif action=='resize' and tree and h in rectangles:
            ws.dirty=tree.resize(h,'horizontal' if parts[1]=='width' else 'vertical',float(parts[2])) or ws.dirty
        refresh(); return True
    try:
        mods={'alt':1,'ctrl':2,'shift':4,'win':8}; keys={'space':32,'left':37,'up':38,'right':39,'down':40}|{f'f{i}':111+i for i in range(1,25)}
        for i,(binding,cmd) in enumerate(cfg['bindings'].items(),1):
            parts=binding.lower().split('+'); mask=0x4000
            for m in cfg['modifier']+parts[:-1]: mask|=mods[m]
            key=parts[-1]; vk=keys.get(key,ord(key.upper()) if len(key)==1 else 0)
            if not vk or not register(None,i,mask,vk): raise RuntimeError(f'Atalho indisponivel: {binding}')
            registered[i]=cmd
        tid=timer(None,0,poll,None)
        if not tid: raise RuntimeError('Falha no timer')
        refresh(); msg=W.MSG()
        while True:
            result=getmsg(C.byref(msg),None,0,0)
            if result<=0: break
            if msg.message==0x113: refresh()
            elif msg.message==0x312 and msg.wParam in registered:
                if not command(registered[msg.wParam]): break
    finally:
        border.clear()
        if tid: kill(None,tid)
        for i in registered: unregister(None,i)
        restore_all()
        desktops.close()
        api(k,'CloseHandle',B,[W.HANDLE])(mutex)

if __name__=='__main__':
    logging.basicConfig(filename=ROOT/'wm.log',level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    try:
        if sys.platform == 'win32':
            version = sys.getwindowsversion()
            logging.info('Iniciando gerenciador v0.2.3; Windows %s.%s build %s', version.major, version.minor, version.build)
        main()
    except KeyboardInterrupt:
        logging.info('Interrupcao solicitada pelo usuario (Ctrl+C)')
        print('\nGerenciador encerrado.')
    except Exception:
        logging.exception('Falha no gerenciador'); raise
    finally:
        logging.info('Processo do gerenciador finalizado')
