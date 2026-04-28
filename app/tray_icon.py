from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import pyqtSignal
from pathlib import Path
from loguru import logger


class TrayIcon(QSystemTrayIcon):
    quit_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_icon()
        self._setup_menu()
        
    def _setup_icon(self):
        icon_path = Path(__file__).parent.parent / "assets" / "icons" / "tray_icon.png"
        if icon_path.exists():
            self.setIcon(QIcon(str(icon_path)))
        else:
            from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont
            pixmap = QPixmap(64, 64)
            pixmap.fill(Qt.GlobalColor.transparent)
            
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(QColor(100, 200, 255))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(4, 4, 56, 56)
            
            painter.setBrush(QColor(255, 255, 255))
            painter.drawEllipse(18, 20, 10, 10)
            painter.drawEllipse(36, 20, 10, 10)
            
            painter.setBrush(QColor(255, 150, 150))
            painter.drawEllipse(28, 38, 8, 6)
            
            painter.end()
            
            self.setIcon(QIcon(pixmap))
            
        self.setToolTip("AI Desktop Pet")
        
    def _setup_menu(self):
        menu = QMenu()
        
        show_action = QAction("显示/隐藏", self)
        show_action.triggered.connect(self._toggle_window)
        menu.addAction(show_action)
        
        settings_action = QAction("设置", self)
        settings_action.triggered.connect(self._on_settings)
        menu.addAction(settings_action)
        
        menu.addSeparator()
        
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self._on_quit)
        menu.addAction(quit_action)
        
        self.setContextMenu(menu)
        
    def _toggle_window(self):
        if self.parent():
            self.parent().toggle_visibility()
            
    def _on_settings(self):
        self.settings_requested.emit()
        logger.info("Settings requested")
        
    def _on_quit(self):
        self.quit_requested.emit()
        if self.parent():
            self.parent().quit_app()
