from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout, QGraphicsDropShadowEffect
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath
from loguru import logger


class ChatBubble(QFrame):
    def __init__(self, parent=None, is_user: bool = False):
        super().__init__(parent)
        self._is_user = is_user
        self._opacity = 1.0
        self._text = ""
        
        self._setup_ui()
        self._setup_animation()
        
    def _setup_ui(self):
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        
        self._label = QLabel(self)
        self._label.setWordWrap(True)
        self._label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        
        font = QFont("Microsoft YaHei", 10)
        self._label.setFont(font)
        
        if self._is_user:
            self._label.setStyleSheet("""
                QLabel {
                    color: #ffffff;
                    background: transparent;
                }
            """)
            self.setStyleSheet("""
                ChatBubble {
                    background-color: rgba(52, 152, 219, 200);
                    border-radius: 12px;
                }
            """)
        else:
            self._label.setStyleSheet("""
                QLabel {
                    color: #2c3e50;
                    background: transparent;
                }
            """)
            self.setStyleSheet("""
                ChatBubble {
                    background-color: rgba(255, 255, 255, 230);
                    border-radius: 12px;
                }
            """)
            
        layout.addWidget(self._label)
        self.setLayout(layout)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(10)
        shadow.setColor(QColor(0, 0, 0, 50))
        shadow.setOffset(2, 2)
        self.setGraphicsEffect(shadow)
        
    def _setup_animation(self):
        self._fade_animation = QPropertyAnimation(self, b"opacity")
        self._fade_animation.setDuration(200)
        self._fade_animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
        
    def get_opacity(self):
        return self._opacity
        
    def set_opacity(self, value):
        self._opacity = value
        self.update()
        
    opacity = pyqtProperty(float, get_opacity, set_opacity)
        
    def set_text(self, text: str):
        self._text = text
        self._label.setText(text)
        self.adjustSize()
        
    def append_text(self, text: str):
        self._text += text
        self._label.setText(self._text)
        self.adjustSize()
        
    def get_text(self) -> str:
        return self._text
        
    def fade_in(self):
        self._fade_animation.setStartValue(0.0)
        self._fade_animation.setEndValue(1.0)
        self._fade_animation.start()
        
    def fade_out(self):
        self._fade_animation.setStartValue(1.0)
        self._fade_animation.setEndValue(0.0)
        self._fade_animation.finished.connect(self.hide)
        self._fade_animation.start()
        
    def show_temporarily(self, duration_ms: int = 5000):
        self.show()
        self.fade_in()
        QTimer.singleShot(duration_ms, self.fade_out)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(self._opacity)
        
        path = QPainterPath()
        rect = self.rect()
        radius = 12
        
        path.moveTo(rect.left() + radius, rect.top())
        path.lineTo(rect.right() - radius, rect.top())
        path.quadTo(rect.right(), rect.top(), rect.right(), rect.top() + radius)
        path.lineTo(rect.right(), rect.bottom() - radius)
        path.quadTo(rect.right(), rect.bottom(), rect.right() - radius, rect.bottom())
        path.lineTo(rect.left() + radius, rect.bottom())
        path.quadTo(rect.left(), rect.bottom(), rect.left(), rect.bottom() - radius)
        path.lineTo(rect.left(), rect.top() + radius)
        path.quadTo(rect.left(), rect.top(), rect.left() + radius, rect.top())
        
        if self._is_user:
            painter.fillPath(path, QColor(52, 152, 219, 200))
        else:
            painter.fillPath(path, QColor(255, 255, 255, 230))
            
        super().paintEvent(event)
