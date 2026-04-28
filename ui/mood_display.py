from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont
from enum import Enum
from dataclasses import dataclass
from typing import Tuple
from loguru import logger


class MoodType(Enum):
    HAPPY = ("happy", "#FFD700", "#FFA500")
    EXCITED = ("excited", "#FF69B4", "#FF1493")
    CALM = ("calm", "#87CEEB", "#4682B4")
    SAD = ("sad", "#9370DB", "#8A2BE2")
    ANGRY = ("angry", "#FF6347", "#DC143C")
    SLEEPY = ("sleepy", "#DDA0DD", "#BA55D3")
    CURIOUS = ("curious", "#98FB98", "#32CD32")


@dataclass
class MoodState:
    mood_type: MoodType
    intensity: float = 0.5
    
    def get_color(self) -> Tuple[QColor, QColor]:
        colors = self.mood_type.value[1:3]
        primary = QColor(colors[0])
        secondary = QColor(colors[1])
        return primary, secondary


class MoodDisplay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._mood = MoodState(MoodType.CALM)
        self._transition_progress = 1.0
        self._previous_mood = None
        
        self._setup_ui()
        
    def _setup_ui(self):
        self.setFixedSize(80, 30)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self._decay_timer = QTimer(self)
        self._decay_timer.timeout.connect(self._decay_mood)
        
    def set_mood(self, mood_type: MoodType, intensity: float = 0.5):
        self._previous_mood = self._mood
        self._mood = MoodState(mood_type, min(1.0, max(0.0, intensity)))
        self._transition_progress = 0.0
        
        self._start_transition()
        logger.debug(f"Mood changed to: {mood_type.value[0]} (intensity: {intensity})")
        
    def _start_transition(self):
        self._transition_timer = QTimer(self)
        self._transition_timer.timeout.connect(self._update_transition)
        self._transition_timer.start(16)
        
    def _update_transition(self):
        self._transition_progress += 0.05
        if self._transition_progress >= 1.0:
            self._transition_progress = 1.0
            self._transition_timer.stop()
        self.update()
        
    def _decay_mood(self):
        if self._mood.intensity > 0.1:
            self._mood.intensity *= 0.99
        else:
            self._mood = MoodState(MoodType.CALM, 0.5)
            self._decay_timer.stop()
        self.update()
        
    def start_decay(self, interval_ms: int = 1000):
        self._decay_timer.start(interval_ms)
        
    def stop_decay(self):
        self._decay_timer.stop()
        
    def get_current_mood(self) -> MoodState:
        return self._mood
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        primary, secondary = self._mood.get_color()
        
        if self._previous_mood and self._transition_progress < 1.0:
            prev_primary, prev_secondary = self._previous_mood.get_color()
            t = self._transition_progress
            primary = QColor(
                int(prev_primary.red() * (1 - t) + primary.red() * t),
                int(prev_primary.green() * (1 - t) + primary.green() * t),
                int(prev_primary.blue() * (1 - t) + primary.blue() * t)
            )
            
        painter.setPen(Qt.PenStyle.NoPen)
        
        gradient_radius = self.width() // 2
        center_x = self.width() // 2
        center_y = self.height() // 2
        
        for i in range(3):
            radius = gradient_radius - i * 5
            alpha = int(150 * self._mood.intensity * (1 - i * 0.3))
            color = QColor(primary.red(), primary.green(), primary.blue(), alpha)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(center_x - radius, center_y - radius,
                              radius * 2, radius * 2)
                              
        font = QFont("Segoe UI Emoji", 12)
        painter.setFont(font)
        painter.setPen(QPen(QColor(255, 255, 255, 200)))
        
        emoji_map = {
            MoodType.HAPPY: "😊",
            MoodType.EXCITED: "🤩",
            MoodType.CALM: "😌",
            MoodType.SAD: "😢",
            MoodType.ANGRY: "😠",
            MoodType.SLEEPY: "😴",
            MoodType.CURIOUS: "🤔"
        }
        
        emoji = emoji_map.get(self._mood.mood_type, "😐")
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, emoji)
