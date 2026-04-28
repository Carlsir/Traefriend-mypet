from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QCursor
from loguru import logger

from .click_through import ClickThroughManager
from .drag_manager import DragManager
from .tray_icon import TrayIcon
from renderer.gl_widget import GLWidget


class PetWindow(QWidget):
    def __init__(self, config: dict):
        super().__init__()
        self.config = config
        self._drag_pos = QPoint()
        self._is_dragging = False
        
        self._setup_window()
        self._setup_ui()
        self._setup_managers()
        
    def _setup_window(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        
        pet_config = self.config.get("pet", {})
        window_width = 400
        window_height = 500
        
        position = pet_config.get("position", {})
        x = position.get("x", 100)
        y = position.get("y", 800)
        
        self.setGeometry(x, y, window_width, window_height)
        self.setWindowTitle(f"{pet_config.get('name', 'AI Pet')} - Desktop Pet")
        
        self.setMouseTracking(True)
        
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        self.gl_widget = GLWidget(self.config, self)
        layout.addWidget(self.gl_widget)
        
        self.setLayout(layout)
        
    def _setup_managers(self):
        self.click_through = ClickThroughManager(self)
        self.drag_manager = DragManager(self)
        self.tray_icon = TrayIcon(self)
        self.tray_icon.show()
        
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._is_dragging = True
            self.click_through.disable_click_through()
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event):
        if self._is_dragging:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)
        
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_dragging = False
        super().mouseReleaseEvent(event)
        
    def enterEvent(self, event):
        self.click_through.disable_click_through()
        super().enterEvent(event)
        
    def leaveEvent(self, event):
        if not self._is_dragging:
            self.click_through.enable_click_through()
        super().leaveEvent(event)
        
    def closeEvent(self, event):
        self.tray_icon.hide()
        super().closeEvent(event)
        
    def toggle_visibility(self):
        if self.isVisible():
            self.hide()
            logger.info("Window hidden")
        else:
            self.show()
            logger.info("Window shown")
            
    def quit_app(self):
        logger.info("Quitting application...")
        self.tray_icon.hide()
        self.close()
        from PyQt6.QtWidgets import QApplication
        QApplication.instance().quit()
