from dataclasses import dataclass

@dataclass
class Node:
    hwnd: int = 0
    axis: str = 'horizontal'
    ratio: float = .5
    first: 'Node | None' = None
    second: 'Node | None' = None

    def leaves(self):
        return [self] if self.hwnd else self.first.leaves()+self.second.leaves()

    def insert(self, target, hwnd, axis):
        leaf = next((n for n in self.leaves() if n.hwnd == target), self.leaves()[-1])
        leaf.first, leaf.second = Node(leaf.hwnd), Node(hwnd)
        leaf.hwnd, leaf.axis, leaf.ratio = 0, axis, .5

    def remove(self, hwnd):
        if self.hwnd: return None if self.hwnd == hwnd else self
        self.first = self.first.remove(hwnd)
        self.second = self.second.remove(hwnd)
        return self if self.first and self.second else self.first or self.second

    def rectangles(self, rect, gap):
        if self.hwnd: return {self.hwnd: rect}
        x,y,w,h = rect
        if self.axis == 'horizontal':
            g=min(gap,max(0,w-2)); a=max(1,int((w-g)*self.ratio)); b=max(1,w-g-a)
            r1,r2=(x,y,a,h),(x+a+g,y,b,h)
        else:
            g=min(gap,max(0,h-2)); a=max(1,int((h-g)*self.ratio)); b=max(1,h-g-a)
            r1,r2=(x,y,w,a),(x,y+a+g,w,b)
        return self.first.rectangles(r1,gap)|self.second.rectangles(r2,gap)

    def resize(self, hwnd, axis, delta):
        if self.hwnd: return False
        left = any(n.hwnd==hwnd for n in self.first.leaves())
        child = self.first if left else self.second
        if child.resize(hwnd,axis,delta): return True
        if self.axis != axis: return False
        self.ratio=max(.15,min(.85,self.ratio+delta*(1 if left else -1)))
        return True

def fullscreen_rect(monitor, window, frame):
    """Window rect (x,y,w,h) that makes the visible frame cover the monitor.

    monitor and frame are (left, top, right, bottom). The difference between
    window and frame is the invisible resize border Windows 10/11 adds.
    """
    x,y,w,h = window
    dl,dt = frame[0]-x, frame[1]-y
    dr,db = x+w-frame[2], y+h-frame[3]
    return (monitor[0]-dl, monitor[1]-dt, monitor[2]-monitor[0]+dl+dr, monitor[3]-monitor[1]+dt+db)

def neighbor(rects, hwnd, direction):
    if hwnd not in rects: return None
    def center(r): return r[0]+r[2]/2,r[1]+r[3]/2
    x,y=center(rects[hwnd]); candidates=[]
    for k,r in rects.items():
        if k==hwnd: continue
        a,b=center(r); dx,dy=a-x,b-y
        p,s={'left':(-dx,dy),'right':(dx,dy),'up':(-dy,dx),'down':(dy,dx)}[direction]
        if p>0: candidates.append((p+2*abs(s),k))
    return min(candidates)[1] if candidates else None
