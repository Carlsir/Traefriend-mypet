import sys
from ctypes import windll, c_int, byref
from loguru import logger

if sys.platform == "win32":
    import win32gui
    import win32con
    import win32api


class ClickThroughManager:
    WS_EX_TRANSPARENT = 0x00000020
    WS_EX_LAYERED = 0x00080000
    GWL_EXSTYLE = -20
    
    def __init__(self, window):
        self.window = window
        self._is_click_through = False
        self._hwnd = None
        
        if sys.platform == "win32":
            self._hwnd = int(window.winId())
            self._original_style = self._get_window_style()
            
    def _get_window_style(self) -> int:
        if sys.platform == "win32" and self._hwnd:
            return win32gui.GetWindowLong(self._hwnd, win32con.GWL_EXSTYLE)
        return 0
        
    def _set_window_style(self, style: int):
        if sys.platform == "win32" and self._hwnd:
            win32gui.SetWindowLong(self._hwnd, win32con.GWL_EXSTYLE, style)
            
    def enable_click_through(self):
        if sys.platform == "win32" and self._hwnd and not self._is_click_through:
            current_style = self._get_window_style()
            new_style = current_style | self.WS_EX_TRANSPARENT | self.WS_EX_LAYERED
            self._set_window_style(new_style)
            self._is_click_through = True
            logger.debug("Click-through enabled")
            
    def disable_click_through(self):
        if sys.platform == "win32" and self._hwnd and self._is_click_through:
            current_style = self._get_window_style()
            new_style = current_style & ~self.WS_EX_TRANSPARENT
            if not (new_style & self.WS_EX_LAYERED):
                new_style |= self.WS_EX_LAYERED
            self._set_window_style(new_style)
            self._is_click_through = False
            logger.debug("Click-through disabled")
            
    def is_click_through(self) -> bool:
        return self._is_click_through
