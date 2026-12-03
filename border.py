import ctypes as C
from ctypes import wintypes as W
import logging
import re
import sys

DWMWA_BORDER_COLOR = 34
DWMWA_COLOR_DEFAULT = 0xFFFFFFFF


class ActiveBorder:
    def __init__(self, config):
        self.enabled = config.get("enabled", True)
        self.color = self.parse_color(config.get("color", "#FF9800"))
        self.current = None
        if not self.enabled:
            logging.info("Borda desabilitada na configuracao")
            return
        if sys.platform != "win32" or not self.supports_build(sys.getwindowsversion().build):
            self.enabled = False
            logging.info("Borda desabilitada: requer Windows 11 build 22000 ou superior")
            return
        self.dwm = C.WinDLL("dwmapi")
        self.set_attribute = self.dwm.DwmSetWindowAttribute
        self.set_attribute.argtypes = [W.HWND, W.DWORD, C.c_void_p, W.DWORD]
        self.set_attribute.restype = C.c_long

    @staticmethod
    def supports_build(build):
        return build >= 22000

    @staticmethod
    def parse_color(value):
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("A cor deve utilizar o formato #RRGGBB")
        red, green, blue = (int(value[i:i+2], 16) for i in (1, 3, 5))
        return red | (green << 8) | (blue << 16)

    def apply(self, hwnd, color):
        if not hwnd:
            return False
        value = W.DWORD(color)
        result = self.set_attribute(hwnd, DWMWA_BORDER_COLOR, C.byref(value), C.sizeof(value))
        if result != 0:
            logging.debug("Falha ao alterar borda: %s (%s)", hwnd, result)
        return result == 0

    def update(self, hwnd):
        if not self.enabled:
            self.clear()
            return
        if hwnd == self.current:
            return
        self.clear()
        if hwnd and self.apply(hwnd, self.color):
            self.current = hwnd

    def clear(self):
        if self.current:
            self.apply(self.current, DWMWA_COLOR_DEFAULT)
        self.current = None
