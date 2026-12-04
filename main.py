import ctypes as C
from ctypes import wintypes as W
import sys, logging
from pathlib import Path
from layout import neighbor, fullscreen_rect
from desktop import Desktops
from state import Workspace
from border import ActiveBorder
from config import load

ROOT=Path(__file__).resolve().parent
CONFIG=ROOT/'config.json'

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
    cfg=load(CONFIG)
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
    fullscreen={}  # desktop key -> (hwnd, rect anterior, estava topmost)
    def file_stamp():
        try: s=CONFIG.stat(); return s.st_mtime_ns,s.st_size
        except OSError: return None
    stamp=file_stamp()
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
        for key in list(fullscreen): leave_fullscreen(key)
        for h in list(original): restore(h)
    def enter_fullscreen(key,h):
        r=getrect(h); mi=MI(); mi.cbSize=C.sizeof(mi)
        if not r or not info(primary,C.byref(mi)): return
        fb=W.RECT()  # moldura visivel, sem a borda invisivel de redimensionamento
        frame=(fb.left,fb.top,fb.right,fb.bottom) if cloak(h,9,C.byref(fb),C.sizeof(fb))==0 else (r[0],r[1],r[0]+r[2],r[1]+r[3])
        m=mi.rcMonitor
        target=fullscreen_rect((m.left,m.top,m.right,m.bottom),r,frame)
        top=bool(getlong(h,-20)&8)
        if pos(h,C.c_void_p(-1),*target,0x10): fullscreen[key]=(h,r,top)
        else: logging.warning('Fullscreen falhou: %s',h)
    def leave_fullscreen(key):
        h,prev,top=fullscreen.pop(key)
        if not exists(h): return
        after=C.c_void_p(-1 if top else -2)
        if iconic(h) or zoomed(h):
            pos(h,after,0,0,0,0,0x13); return
        ws=spaces.get(key)
        pos(h,after,*((ws.rectangles.get(h) if ws else None) or prev),0x10)
    def refresh():
        if not enabled:
            border.clear()
            return
        for key,(h,_,_) in list(fullscreen.items()):
            if not exists(h) or iconic(h) or zoomed(h): leave_fullscreen(key)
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
                ws.add(h,cfg['default_split'])
            if foreground in handles: ws.last_focus=foreground
            mi=MI(); mi.cbSize=C.sizeof(mi)
            if not info(primary,C.byref(mi)) or not ws.tree: continue
            r=mi.rcWork; outer=cfg['outer_gap']
            new=ws.tree.rectangles((r.left+outer,r.top+outer,max(1,r.right-r.left-2*outer),max(1,r.bottom-r.top-2*outer)),cfg['inner_gap'])
            if ws.dirty or new!=ws.rectangles:
                ws.rectangles=new
                for h,r in new.items():
                    if h in handles and desktops.active(h) and desktops.id(h)==key and h!=(fullscreen.get(key) or (0,))[0]:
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
        if action=='fullscreen':
            if key in fullscreen: leave_fullscreen(key)
            elif eligible(h): enter_fullscreen(key,h)
            refresh(); return True
        if key in fullscreen: return True  # com fullscreen ativo so o proprio fullscreen responde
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
    def bind(hotkeys):
        for i in list(registered): unregister(None,i)
        registered.clear()
        for i,(mask,vk,cmd,label) in enumerate(hotkeys,1):
            if not register(None,i,mask,vk):
                for j in list(registered): unregister(None,j)
                registered.clear()
                raise RuntimeError(f'Atalho indisponivel: {label}')
            registered[i]=cmd
    def check_reload():
        nonlocal cfg,border,tid,stamp
        now=file_stamp()
        if now==stamp: return
        stamp=now  # uma falha so e registrada uma vez por alteracao do arquivo
        try:
            new=load(CONFIG)
            new_border=ActiveBorder(new.get('active_border',{}))
            if new['hotkeys']!=cfg['hotkeys']:
                try: bind(new['hotkeys'])
                except RuntimeError:
                    bind(cfg['hotkeys']); raise
            if new['poll_ms']!=cfg['poll_ms']:
                t=timer(None,0,new['poll_ms'],None)
                if t: kill(None,tid); tid=t
                else: logging.warning('Novo poll_ms recusado pelo Windows; mantido o anterior'); new['poll_ms']=cfg['poll_ms']
        except Exception as e:
            logging.warning('Configuracao recusada, mantida a anterior: %s',e); return
        border.clear(); border=new_border; cfg=new
        for ws in spaces.values(): ws.dirty=True
        logging.info('Configuracao recarregada')
    try:
        bind(cfg['hotkeys'])
        tid=timer(None,0,cfg['poll_ms'],None)
        if not tid: raise RuntimeError('Falha no timer')
        refresh(); msg=W.MSG()
        while True:
            result=getmsg(C.byref(msg),None,0,0)
            if result<=0: break
            if msg.message==0x113: check_reload(); refresh()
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
            logging.info('Iniciando gerenciador v0.3.0; Windows %s.%s build %s', version.major, version.minor, version.build)
        main()
    except KeyboardInterrupt:
        logging.info('Interrupcao solicitada pelo usuario (Ctrl+C)')
        print('\nGerenciador encerrado.')
    except Exception:
        logging.exception('Falha no gerenciador'); raise
    finally:
        logging.info('Processo do gerenciador finalizado')
