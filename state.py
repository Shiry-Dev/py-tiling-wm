from dataclasses import dataclass, field
from layout import Node

@dataclass
class Workspace:
    tree: Node | None = None
    rectangles: dict = field(default_factory=dict)
    last_focus: int | None = None
    pending: str | None = None
    anchor: int | None = None
    dirty: bool = True

    def arm(self, axis, hwnd):
        self.pending, self.anchor = axis, hwnd

    def add(self, hwnd, default):
        if self.tree:
            self.tree.insert(self.anchor if self.pending else self.last_focus, hwnd, self.pending or default)
            self.pending = self.anchor = None
        else:
            self.tree = Node(hwnd)
        self.last_focus = hwnd
        self.dirty = True

    def remove(self, hwnd):
        self.tree = self.tree.remove(hwnd)
        if self.last_focus == hwnd: self.last_focus = None
        if self.anchor == hwnd: self.anchor = None
        self.dirty = True
