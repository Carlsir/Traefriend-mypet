from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont
from enum import Enum
from loguru import logger


class VoiceState(Enum):
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    ERROR = "error"


class VoiceIndicator(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = VoiceState.IDLE
        self._pulse_phase = 0.0
        self._amplitude = 0.0
        self._target_amplitude = 0.0
        
        self._setup_ui()
        self._setup_animation()
        
    def _setup_ui(self):
        self.setFixedSize(60, 60)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self._animation_timer = QTimer(self)
        self._animation_timer.timeout.connect(self._update_animation)
        self._animation_timer.start(16)
        
    def _setup_animation(self):
        self._pulse_animation = QPropertyAnimation(self, b"pulsePhase")
        self._pulse_animation.setDuration(1000)
        self._pulse_animation.setStartValue(0.0)
        self._pulse_animation.setEndValue(1.0)
        self._pulse_animation.setLoopCount(-1)
        self._pulse_animation.setEasingCurve(QEasingCurve.Type.InOutSine)
        
    def get_pulse_phase(self):
        return self._pulse_phase
        
    def set_pulse_phase(self, value):
        self._pulse_phase = value
        self.update()
        
    pulsePhase = pyqtProperty(float, get_pulse_phase, set_pulse_phase)
        
    def set_state(self, state: VoiceState):
        self._state = state
        
        if state == VoiceState.IDLE:
            self._target_amplitude = 0.0
            self._pulse_animation.stop()
        elif state == VoiceState.LISTENING:
            self._target_amplitude = 0.5
            self._pulse_animation.start()
        elif state == VoiceState.PROCESSING:
            self._target_amplitude = 0.3
            self._pulse_animation.start()
        elif state == VoiceState.SPEAKING:
            self._target_amplitude = 0.8
            self._pulse_animation.start()
        elif state == VoiceState.ERROR:
            self._target_amplitude = 0.6
            self._pulse_animation.stop()
            
        logger.debug(f"Voice indicator state: {state.value}")
        self.update()
        
    def get_state(self) -> VoiceState:
        return self._state
        
    def _update_animation(self):
        if abs(self._amplitude - self._target_amplitude) > 0.01:
            self._amplitude += (self._target_amplitude - self._amplitude) * 0.1
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        center_x = self.width() // 2
        center_y = self.height() // 2
        base_radius = 20
        
        if self._state == VoiceState.IDLE:
            painter.setPen(QPen(QColor(200, 200, 200), 2))
            painter.setBrush(QBrush(QColor(180, 180, 180, 100)))
            painter.drawEllipse(center_x - base_radius, center_y - base_radius, 
                              base_radius * 2, base_radius * 2)
            
            painter.setPen(QPen(QColor(100, 100, 100), 2))
            mic_y = center_y - 5
            painter.drawRoundedRect(center_x - 6, mic_y, 12, 16, 3, 3)
            painter.drawLine(center_x - 8, center_y + 8, center_x + 8, center_y + 8)
            painter.drawLine(center_x, center_y + 8, center_x, center_y + 14)
            
        elif self._state == VoiceState.LISTENING:
            pulse = self._pulse_phase * 2 * 3.14159
            wave = abs(pulse - 3.14159) / 3.14159
            
            outer_radius = base_radius + int(wave * 10 * self._amplitude)
            
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(52, 152, 219, int(100 * (1 - wave)))))
            painter.drawEllipse(center_x - outer_radius, center_y - outer_radius,
                              outer_radius * 2, outer_radius * 2)
            
            painter.setBrush(QBrush(QColor(52, 152, 219, 200)))
            painter.drawEllipse(center_x - base_radius, center_y - base_radius,
                              base_radius * 2, base_radius * 2)
            
            painter.setPen(QPen(QColor(255, 255, 255), 2))
            mic_y = center_y - 5
            painter.drawRoundedRect(center_x - 6, mic_y, 12, 16, 3, 3)
            
        elif self._state == VoiceState.PROCESSING:
            pulse = self._pulse_phase * 2 * 3.14159
            wave = abs(pulse - 3.14159) / 3.14159
            
            painter.setPen(Qt.PenStyle.NoPen)
            
            for i in range(3):
                dot_radius = 4 + int(wave * 3)
                x = center_x - 15 + i * 15
                alpha = int(200 * (0.5 + 0.5 * abs(pulse - i * 2.094) / 2.094))
                painter.setBrush(QBrush(QColor(155, 89, 182, alpha)))
                painter.drawEllipse(x - dot_radius, center_y - dot_radius,
                                  dot_radius * 2, dot_radius * 2)
                                  
        elif self._state == VoiceState.SPEAKING:
            pulse = self._pulse_phase * 2 * 3.14159
            
            painter.setPen(Qt.PenStyle.NoPen)
            
            for i in range(4):
                bar_height = 8 + int(abs(pulse - i * 1.57) * 10 * self._amplitude)
                x = center_x - 18 + i * 12
                y = center_y - bar_height // 2
                
                painter.setBrush(QBrush(QColor(46, 204, 113, 220)))
                painter.drawRoundedRect(x, y, 8, bar_height, 2, 2)
                
        elif self._state == VoiceState.ERROR:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(231, 76, 60, 180)))
            painter.drawEllipse(center_x - base_radius, center_y - base_radius,
                              base_radius * 2, base_radius * 2)
            
            painter.setPen(QPen(QColor(255, 255, 255), 3))
            painter.drawLine(center_x - 8, center_y - 8, center_x + 8, center_y + 8)
            painter.drawLine(center_x + 8, center_y - 8, center_x - 8, center_y + 8)
