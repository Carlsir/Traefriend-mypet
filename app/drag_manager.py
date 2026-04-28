from PyQt6.QtCore import QObject, QPoint
from loguru import logger


class DragManager(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self._drag_pos = QPoint()
        self._is_dragging = False
        
    def start_drag(self, pos: QPoint):
        self._drag_pos = pos - self.window.frameGeometry().topLeft()
        self._is_dragging = True
        logger.debug(f"Drag started at {pos}")
        
    def update_drag(self, global_pos: QPoint):
        if self._is_dragging:
            new_pos = global_pos - self._drag_pos
            self.window.move(new_pos)
            
    def end_drag(self):
        if self._is_dragging:
            self._is_dragging = False
            logger.debug(f"Drag ended at {self.window.pos()}")
            
    def is_dragging(self) -> bool:
        return self._is_dragging
