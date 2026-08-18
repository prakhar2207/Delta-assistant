# pyside_avatar_gui.py
"""
Modern PySide6 / Qt 2D Avatar AI GUI for Delta Assistant.
Features:
  - Translucent frameless floating window (Always-on-Top).
  - 60 FPS GPU-accelerated QPainter 2D avatar animations (Idle, Listening, Thinking, Speaking).
  - Real-time parametric frequency audio wave visualization.
  - Floating control bar with quick actions (Mute, Vision Perception, Voice Calibration, Exit).
  - Thread-safe Qt Signals for background thread communication.
"""

import sys
import math
import time
import random
import logging
from typing import Optional

try:
    from PySide6.QtCore import Qt, QTimer, QPoint, Signal, QRectF, QPointF
    from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QLinearGradient, QPainterPath
    from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect
    HAS_PYSIDE = True
except ImportError:
    try:
        from PyQt5.QtCore import Qt, QTimer, QPoint, pyqtSignal as Signal, QRectF, QPointF
        from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QLinearGradient, QPainterPath
        from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect
        HAS_PYSIDE = True
    except ImportError:
        HAS_PYSIDE = False

logger = logging.getLogger("pyside_avatar_gui")


if HAS_PYSIDE:
    class AvatarCanvasWidget(QWidget):
        """60 FPS QPainter 2D Animated AI Avatar Canvas."""
        def __init__(self, parent=None):
            super().__init__(parent)
            self.setMinimumSize(180, 180)
            
            self.state = "idle"  # idle, listening, thinking, speaking
            self.is_speaking = False
            self.phase = 0.0
            
            # Animation state variables
            self.eye_open_ratio = 1.0
            self.blink_timer = 0
            self.pulse_scale = 1.0
            self.wave_amplitudes = [0.0] * 8
            
            # 60 FPS Animation Timer (16ms)
            self.anim_timer = QTimer(self)
            self.anim_timer.timeout.connect(self._update_animation)
            self.anim_timer.start(16)

        def set_state(self, state: str):
            """Update avatar state mode (idle, listening, thinking, speaking)."""
            self.state = state
            self.update()

        def set_speaking(self, speaking: bool):
            """Update speaking waveform mode."""
            self.is_speaking = speaking
            if speaking:
                self.state = "speaking"
            elif self.state == "speaking":
                self.state = "idle"
            self.update()

        def _update_animation(self):
            """60 FPS animation step calculation."""
            self.phase += 0.05
            
            # Blink animation logic
            self.blink_timer += 1
            if self.blink_timer > 180:
                self.eye_open_ratio -= 0.15
                if self.eye_open_ratio <= 0.0:
                    self.eye_open_ratio = 0.0
                    self.blink_timer = 0
            elif self.eye_open_ratio < 1.0:
                self.eye_open_ratio += 0.2
                if self.eye_open_ratio > 1.0:
                    self.eye_open_ratio = 1.0

            # Breathing pulse calculation
            self.pulse_scale = 1.0 + 0.05 * math.sin(self.phase * 0.8)

            # Waveform frequency simulation for speaking
            if self.is_speaking or self.state == "speaking":
                for i in range(len(self.wave_amplitudes)):
                    target = random.uniform(15, 45)
                    self.wave_amplitudes[i] += (target - self.wave_amplitudes[i]) * 0.3
            else:
                for i in range(len(self.wave_amplitudes)):
                    self.wave_amplitudes[i] *= 0.8

            self.update()

        def paintEvent(self, event):
            """Render GPU-accelerated 2D AI Avatar."""
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)

            w, h = self.width(), self.height()
            center_x, center_y = w / 2.0, h / 2.0
            base_radius = min(w, h) * 0.32

            # ── 1. Outer Glow Aura ─────────────────────────────────────────────
            glow_grad = QRadialGradient(center_x, center_y, base_radius * 1.8)
            if self.state == "listening":
                glow_grad.setColorAt(0.0, QColor(56, 189, 248, 160))  # Vibrant Cyan
                glow_grad.setColorAt(0.6, QColor(139, 92, 246, 80))   # Purple
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            elif self.state == "thinking":
                glow_grad.setColorAt(0.0, QColor(168, 85, 247, 180))  # Neon Violet
                glow_grad.setColorAt(0.6, QColor(236, 72, 153, 90))   # Pink
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            elif self.state == "speaking" or self.is_speaking:
                glow_grad.setColorAt(0.0, QColor(16, 185, 129, 180))  # Emerald Green
                glow_grad.setColorAt(0.6, QColor(6, 182, 212, 90))    # Cyan
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            else:  # Idle
                glow_grad.setColorAt(0.0, QColor(14, 165, 233, 120))  # Sky Blue
                glow_grad.setColorAt(0.7, QColor(99, 102, 241, 50))   # Indigo
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))

            painter.setBrush(QBrush(glow_grad))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(center_x, center_y), base_radius * 1.7, base_radius * 1.7)

            # ── 2. Rotating Orbital Rings ──────────────────────────────────────
            painter.save()
            painter.translate(center_x, center_y)

            # Ring 1
            painter.save()
            painter.rotate(self.phase * 40 if self.state == "thinking" else self.phase * 15)
            ring_pen = QPen(QColor(56, 189, 248, 180), 2.5, Qt.DashLine)
            painter.setPen(ring_pen)
            painter.drawEllipse(QPointF(0, 0), base_radius * 1.3, base_radius * 1.1)
            painter.restore()

            # Ring 2
            painter.save()
            painter.rotate(-self.phase * 30)
            ring_pen2 = QPen(QColor(168, 85, 247, 160), 2.0, Qt.DotLine)
            painter.setPen(ring_pen2)
            painter.drawEllipse(QPointF(0, 0), base_radius * 1.1, base_radius * 1.3)
            painter.restore()

            painter.restore()

            # ── 3. Core Avatar Orb ─────────────────────────────────────────────
            curr_r = base_radius * self.pulse_scale
            core_grad = QRadialGradient(center_x - curr_r * 0.3, center_y - curr_r * 0.3, curr_r * 1.4)
            core_grad.setColorAt(0.0, QColor(255, 255, 255, 240))
            core_grad.setColorAt(0.3, QColor(14, 165, 233, 230))
            core_grad.setColorAt(0.8, QColor(15, 23, 42, 240))
            core_grad.setColorAt(1.0, QColor(2, 6, 23, 255))

            painter.setBrush(QBrush(core_grad))
            painter.setPen(QPen(QColor(56, 189, 248, 200), 2))
            painter.drawEllipse(QPointF(center_x, center_y), curr_r, curr_r)

            # ── 4. 2D Avatar Eyes & Expression ───────────────────────────────
            eye_offset_x = curr_r * 0.35
            eye_offset_y = -curr_r * 0.15
            eye_width = curr_r * 0.22
            eye_height = (curr_r * 0.35) * self.eye_open_ratio

            eye_brush = QBrush(QColor(255, 255, 255, 240))
            painter.setBrush(eye_brush)
            painter.setPen(Qt.NoPen)

            # Left Eye
            painter.drawEllipse(QPointF(center_x - eye_offset_x, center_y + eye_offset_y), eye_width / 2, max(1.0, eye_height / 2))
            # Right Eye
            painter.drawEllipse(QPointF(center_x + eye_offset_x, center_y + eye_offset_y), eye_width / 2, max(1.0, eye_height / 2))

            # ── 5. Reactive Speaking Audio Waves ─────────────────────────────
            if self.is_speaking or self.state == "speaking":
                painter.setPen(QPen(QColor(56, 189, 248, 220), 3, Qt.SolidLine, Qt.RoundCap))
                num_bars = len(self.wave_amplitudes)
                bar_spacing = 8
                start_x = center_x - ((num_bars * bar_spacing) / 2)
                wave_y = center_y + curr_r * 0.45

                for i, amp in enumerate(self.wave_amplitudes):
                    bx = start_x + (i * bar_spacing)
                    painter.drawLine(QPointF(bx, wave_y - amp / 2), QPointF(bx, wave_y + amp / 2))


    class PySideAvatarGUI(QWidget):
        """Frameless Translucent Floating 2D Avatar AI Window."""
        set_status_signal = Signal(str, str)     # (status_text, state_mode)
        set_speaking_signal = Signal(bool)       # (is_speaking)

        def __init__(self):
            super().__init__()
            self._drag_pos = QPoint()
            
            # Frameless Translucent Window Properties
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setMinimumSize(280, 260)
            self.resize(300, 280)
            
            # Position at bottom-right of screen
            screen_geo = QApplication.primaryScreen().availableGeometry()
            self.move(screen_geo.width() - 320, screen_geo.height() - 320)

            self._init_ui()

            # Connect thread-safe signals
            self.set_status_signal.connect(self._on_status_signal)
            self.set_speaking_signal.connect(self._on_speaking_signal)

        def _init_ui(self):
            layout = QVBoxLayout(self)
            layout.setContentsMargins(10, 10, 10, 10)
            layout.setSpacing(6)

            # Main Card Container
            card = QWidget(self)
            card.setObjectName("cardContainer")
            card.setStyleSheet("""
                QWidget#cardContainer {
                    background-color: rgba(15, 23, 42, 0.92);
                    border: 1.5px solid rgba(56, 189, 248, 0.4);
                    border-radius: 20px;
                }
            """)

            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(25)
            shadow.setColor(QColor(0, 0, 0, 180))
            shadow.setOffset(0, 8)
            card.setGraphicsEffect(shadow)

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 12, 12, 12)
            card_layout.setSpacing(8)

            # Header / Drag Handle Bar
            header_layout = QHBoxLayout()
            header_layout.setContentsMargins(4, 0, 4, 0)
            
            title_lbl = QLabel("🤖 DELTA ASI Voice OS", card)
            title_lbl.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: bold;")
            
            close_btn = QPushButton("✕", card)
            close_btn.setFixedSize(20, 20)
            close_btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(239, 68, 68, 0.2);
                    color: #EF4444;
                    border: none;
                    border-radius: 10px;
                    font-size: 11px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: rgba(239, 68, 68, 0.8);
                    color: white;
                }
            """)
            close_btn.clicked.connect(self.close)

            header_layout.addWidget(title_lbl)
            header_layout.addStretch()
            header_layout.addWidget(close_btn)

            # 2D Avatar Canvas Widget
            self.avatar_canvas = AvatarCanvasWidget(card)

            # Status Badge Label
            self.status_lbl = QLabel("🟢 Delta Active — Listening...", card)
            self.status_lbl.setAlignment(Qt.AlignCenter)
            self.status_lbl.setStyleSheet("""
                QLabel {
                    color: #E2E8F0;
                    font-size: 11px;
                    font-weight: 600;
                    background-color: rgba(30, 41, 59, 0.8);
                    border: 1px solid rgba(56, 189, 248, 0.2);
                    border-radius: 10px;
                    padding: 4px 8px;
                }
            """)

            # Quick Action Control Bar
            control_layout = QHBoxLayout()
            control_layout.setSpacing(6)

            vision_btn = QPushButton("👁️ Vision", card)
            vision_btn.setStyleSheet(self._btn_style("#0EA5E9"))
            vision_btn.clicked.connect(self._trigger_vision)

            calib_btn = QPushButton("🎙️ Calibrate", card)
            calib_btn.setStyleSheet(self._btn_style("#8B5CF6"))
            calib_btn.clicked.connect(self._trigger_calibration)

            control_layout.addWidget(vision_btn)
            control_layout.addWidget(calib_btn)

            card_layout.addLayout(header_layout)
            card_layout.addWidget(self.avatar_canvas, 1)
            card_layout.addWidget(self.status_lbl)
            card_layout.addLayout(control_layout)

            layout.addWidget(card)

        def _btn_style(self, color_hex: str) -> str:
            return f"""
                QPushButton {{
                    background-color: rgba(30, 41, 59, 0.9);
                    color: {color_hex};
                    border: 1px solid {color_hex};
                    border-radius: 8px;
                    font-size: 10px;
                    font-weight: bold;
                    padding: 4px 8px;
                }}
                QPushButton:hover {{
                    background-color: {color_hex};
                    color: #0F172A;
                }}
            """

        def _trigger_vision(self):
            """Trigger screen vision perception via Assistant Brain."""
            self._on_status_signal("👁️ Analyzing Screen...", "thinking")
            try:
                from assistant_brain import assistant_brain
                res = assistant_brain.ask("look at my screen and summarize what is on it")
                self._on_status_signal(f"👁️ {res[:40]}...", "speaking")
            except Exception as e:
                logger.error(f"Vision trigger error: {e}")

        def _trigger_calibration(self):
            """Trigger voice calibration via Assistant Brain."""
            self._on_status_signal("🎙️ Calibrating Voice...", "thinking")
            try:
                from assistant_brain import assistant_brain
                res = assistant_brain.ask("calibrate my voice")
                self._on_status_signal(res, "idle")
            except Exception as e:
                logger.error(f"Calibration trigger error: {e}")

        def _on_status_signal(self, text: str, state: str):
            """Thread-safe status & avatar state update slot."""
            self.status_lbl.setText(text)
            self.avatar_canvas.set_state(state)

        def _on_speaking_signal(self, speaking: bool):
            """Thread-safe speaking waveform toggle slot."""
            self.avatar_canvas.set_speaking(speaking)

        def set_status(self, text: str, state: str = "idle"):
            """External helper method to emit status update."""
            self.set_status_signal.emit(text, state)

        def set_speaking(self, speaking: bool):
            """External helper method to emit speaking waveform update."""
            self.set_speaking_signal.emit(speaking)

        # ── Mouse Drag Event Handlers ──────────────────────────────────────────
        def mousePressEvent(self, event):
            if event.button() == Qt.LeftButton:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                event.accept()

        def mouseMoveEvent(self, event):
            if event.buttons() == Qt.LeftButton and not self._drag_pos.isNull():
                self.move(event.globalPosition().toPoint() - self._drag_pos)
                event.accept()

        def mouseReleaseEvent(self, event):
            self._drag_pos = QPoint()

else:
    class PySideAvatarGUI:
        """Fallback empty GUI class when PySide6 is unavailable."""
        def __init__(self):
            pass
        def show(self):
            pass
        def set_status(self, text: str, state: str = "idle"):
            pass
        def set_speaking(self, speaking: bool):
            pass
