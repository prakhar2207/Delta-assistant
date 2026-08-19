# pyside_avatar_gui.py
"""
Pure 2D Floating Animated Human Face AI Avatar GUI for Delta Assistant.
Features:
  - Frameless Translucent Window (Always-on-Top, draggable): ONLY the 2D Avatar is visible on screen!
  - Real-Time 2D Animated Lip Movement & Mouth Aperture (Lip-Sync speech animation).
  - Ambient breathing head aura & realistic eye blinks.
  - 100% Voice-Controlled interface with zero UI clutter.
"""

import os
import sys
import math
import time
import random
import logging
from typing import Optional

try:
    from PySide6.QtCore import Qt, QTimer, QPoint, Signal, QRectF, QPointF
    from PySide6.QtGui import (
        QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QLinearGradient, 
        QPainterPath, QPixmap, QImage
    )
    from PySide6.QtWidgets import QApplication, QWidget
    HAS_PYSIDE = True
except ImportError:
    try:
        from PyQt5.QtCore import Qt, QTimer, QPoint, pyqtSignal as Signal, QRectF, QPointF
        from PyQt5.QtGui import (
            QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QLinearGradient, 
            QPainterPath, QPixmap, QImage
        )
        from PyQt5.QtWidgets import QApplication, QWidget
        HAS_PYSIDE = True
    except ImportError:
        HAS_PYSIDE = False

logger = logging.getLogger("pyside_avatar_gui")


if HAS_PYSIDE:
    class AvatarCanvasWidget(QWidget):
        """60 FPS Pure 2D Animated Human Face AI Avatar Canvas with Lip-Sync."""
        def __init__(self, parent=None):
            super().__init__(parent)
            self.setMinimumSize(240, 240)
            
            self.state = "idle"  # idle, listening, thinking, speaking
            self.is_speaking = False
            self.phase = 0.0
            
            # Animation state variables
            self.eye_open_ratio = 1.0
            self.blink_timer = 0
            self.pulse_scale = 1.0
            self.mouth_open_amount = 0.0
            self.wave_amplitudes = [0.0] * 8
            
            # Load Peeking Human AI Avatar Texture Asset
            avatar_path = os.path.join(os.path.dirname(__file__), "assets", "peeking_avatar.jpg")
            if not os.path.exists(avatar_path):
                avatar_path = os.path.join(os.path.dirname(__file__), "assets", "human_avatar.jpg")

            self.human_pixmap = None
            if os.path.exists(avatar_path):
                raw_pixmap = QPixmap(avatar_path)
                if not raw_pixmap.isNull():
                    self.human_pixmap = raw_pixmap
                    logger.info(f"👤 Loaded 2D Human Face AI Avatar asset from {os.path.basename(avatar_path)}.")

            # 60 FPS Animation Timer (16ms)
            self.anim_timer = QTimer(self)
            self.anim_timer.timeout.connect(self._update_animation)
            self.anim_timer.start(16)

        def set_state(self, state: str):
            """Update avatar state mode (idle, listening, thinking, speaking)."""
            self.state = state
            self.update()

        def set_speaking(self, speaking: bool):
            """Update speaking lip-sync mode."""
            self.is_speaking = speaking
            if speaking:
                self.state = "speaking"
            elif self.state == "speaking":
                self.state = "idle"
            self.update()

        def _update_animation(self):
            """60 FPS animation step calculation."""
            self.phase += 0.06
            
            # Eye blink logic
            self.blink_timer += 1
            if self.blink_timer > 150:
                self.eye_open_ratio -= 0.25
                if self.eye_open_ratio <= 0.0:
                    self.eye_open_ratio = 0.0
                    self.blink_timer = 0
            elif self.eye_open_ratio < 1.0:
                self.eye_open_ratio += 0.3
                if self.eye_open_ratio > 1.0:
                    self.eye_open_ratio = 1.0

            # Breathing head motion
            self.pulse_scale = 1.0 + 0.025 * math.sin(self.phase * 0.7)

            # Lip movement & mouth opening calculation
            if self.is_speaking or self.state == "speaking":
                # Dynamic mouth opening height synced with speech rhythm
                target_open = 0.4 + 0.5 * abs(math.sin(self.phase * 6.0) * math.cos(self.phase * 3.5))
                self.mouth_open_amount += (target_open - self.mouth_open_amount) * 0.4
                for i in range(len(self.wave_amplitudes)):
                    self.wave_amplitudes[i] = random.uniform(8, 25)
            else:
                self.mouth_open_amount *= 0.7
                for i in range(len(self.wave_amplitudes)):
                    self.wave_amplitudes[i] *= 0.7

            self.update()

        def paintEvent(self, event):
            """Render 2D Animated Human Face AI Avatar with Lip-Sync."""
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)

            w, h = self.width(), self.height()
            center_x, center_y = w / 2.0, h / 2.0
            face_radius = min(w, h) * 0.40

            # ── 1. Background Halo Aura ─────────────────────────────────────────
            glow_grad = QRadialGradient(center_x, center_y, face_radius * 1.5)
            if self.state == "listening":
                glow_grad.setColorAt(0.0, QColor(56, 189, 248, 160))  # Cyan
                glow_grad.setColorAt(0.6, QColor(139, 92, 246, 80))   # Purple
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            elif self.state == "thinking":
                glow_grad.setColorAt(0.0, QColor(168, 85, 247, 180))  # Violet
                glow_grad.setColorAt(0.6, QColor(236, 72, 153, 90))   # Pink
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            elif self.state == "speaking" or self.is_speaking:
                glow_grad.setColorAt(0.0, QColor(16, 185, 129, 180))  # Emerald
                glow_grad.setColorAt(0.6, QColor(6, 182, 212, 90))    # Cyan
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            else:  # Idle
                glow_grad.setColorAt(0.0, QColor(14, 165, 233, 110))  # Sky Blue
                glow_grad.setColorAt(0.7, QColor(99, 102, 241, 40))   # Indigo
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))

            painter.setBrush(QBrush(glow_grad))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(center_x, center_y), face_radius * 1.45, face_radius * 1.45)

            # ── 2. Render 2D Human AI Face Portrait ────────────────────────────
            portrait_r = face_radius * self.pulse_scale
            portrait_rect = QRectF(center_x - portrait_r, center_y - portrait_r, portrait_r * 2, portrait_r * 2)

            if self.human_pixmap and not self.human_pixmap.isNull():
                # Circular Portrait Frame Clip
                painter.save()
                clip_path = QPainterPath()
                clip_path.addEllipse(portrait_rect)
                painter.setClipPath(clip_path)

                scaled_pixmap = self.human_pixmap.scaled(
                    int(portrait_r * 2), int(portrait_r * 2),
                    Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
                )
                painter.drawPixmap(portrait_rect.toRect(), scaled_pixmap)
                painter.restore()

                # Sleek Glowing Neon Border Ring
                border_pen = QPen(QColor(56, 189, 248, 200), 2.5)
                painter.setPen(border_pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(portrait_rect)
            else:
                self._draw_procedural_human_face(painter, center_x, center_y, portrait_r)

            # ── 3. Eye Blink Overlay ───────────────────────────────────────────
            if self.eye_open_ratio < 0.7:
                eye_y = center_y - portrait_r * 0.10
                eye_w = portrait_r * 0.26
                eye_gap = portrait_r * 0.38

                painter.setPen(QPen(QColor(40, 30, 20, 230), 4, Qt.SolidLine, Qt.RoundCap))
                painter.drawLine(QPointF(center_x - eye_gap / 2 - eye_w / 2, eye_y), QPointF(center_x - eye_gap / 2 + eye_w / 2, eye_y))
                painter.drawLine(QPointF(center_x + eye_gap / 2 - eye_w / 2, eye_y), QPointF(center_x + eye_gap / 2 + eye_w / 2, eye_y))

            # ── 4. Animated 2D Lips & Mouth Speech Movement ────────────────────
            mouth_center_y = center_y + portrait_r * 0.32
            mouth_w = portrait_r * 0.36
            open_h = (portrait_r * 0.22) * self.mouth_open_amount

            if self.mouth_open_amount > 0.05:
                # Open Mouth Inner Aperture
                inner_mouth = QPainterPath()
                inner_mouth.addEllipse(center_x - mouth_w / 2, mouth_center_y - open_h / 2, mouth_w, max(2.0, open_h))
                painter.setBrush(QBrush(QColor(180, 40, 40, 230)))
                painter.setPen(Qt.NoPen)
                painter.drawPath(inner_mouth)

                # Upper & Lower Lip Curves
                lip_path = QPainterPath()
                lip_path.moveTo(center_x - mouth_w / 2, mouth_center_y)
                lip_path.quadTo(center_x, mouth_center_y - open_h * 0.6, center_x + mouth_w / 2, mouth_center_y)
                lip_path.quadTo(center_x, mouth_center_y + open_h * 0.7, center_x - mouth_w / 2, mouth_center_y)

                painter.setPen(QPen(QColor(225, 80, 80, 240), 2.5, Qt.SolidLine, Qt.RoundCap))
                painter.setBrush(Qt.NoBrush)
                painter.drawPath(lip_path)

            # ── 5. Audio Wave Spectrum Overlay (Speaking Mode) ────────────────
            if self.is_speaking or self.state == "speaking":
                painter.setPen(QPen(QColor(56, 189, 248, 220), 2.5, Qt.SolidLine, Qt.RoundCap))
                num_bars = len(self.wave_amplitudes)
                spacing = 6
                start_x = center_x - ((num_bars * spacing) / 2)
                wave_y = center_y + portrait_r * 0.75

                for i, amp in enumerate(self.wave_amplitudes):
                    bx = start_x + (i * spacing)
                    painter.drawLine(QPointF(bx, wave_y - amp / 2), QPointF(bx, wave_y + amp / 2))

        def _draw_procedural_human_face(self, painter: QPainter, cx: float, cy: float, radius: float):
            """Procedural 2D Human Vector Face drawing if portrait image is missing."""
            head_rect = QRectF(cx - radius * 0.75, cy - radius * 0.95, radius * 1.5, radius * 1.9)
            head_grad = QLinearGradient(cx, cy - radius, cx, cy + radius)
            head_grad.setColorAt(0.0, QColor(254, 215, 170))
            head_grad.setColorAt(1.0, QColor(251, 146, 60))
            painter.setBrush(QBrush(head_grad))
            painter.setPen(QPen(QColor(56, 189, 248, 180), 2))
            painter.drawEllipse(head_rect)


    class PySideAvatarGUI(QWidget):
        """Frameless Translucent Floating 2D Animated Human Face AI Avatar Window."""
        set_status_signal = Signal(str, str)     # (status_text, state_mode)
        set_speaking_signal = Signal(bool)       # (is_speaking)

        def __init__(self):
            super().__init__()
            self._drag_pos = QPoint()
            
            # Frameless Translucent Window Properties (ONLY the avatar is rendered)
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setMinimumSize(250, 250)
            self.resize(270, 270)
            
            # Position peeking from right edge of primary display by default
            try:
                screen = QApplication.primaryScreen()
                if screen:
                    screen_geo = screen.availableGeometry()
                    # Default: Peeking from right edge, vertically centered
                    default_x = screen_geo.width() - 160  # Peeking out from right border
                    default_y = (screen_geo.height() - 270) // 2
                    self.move(max(50, default_x), max(50, default_y))
                else:
                    self.move(1200, 300)
            except Exception:
                self.move(1200, 300)

            # Single Canvas Widget (NO extra card box, title bar, or buttons)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            
            self.avatar_canvas = AvatarCanvasWidget(self)
            layout.addWidget(self.avatar_canvas)

            # Connect thread-safe signals
            self.set_status_signal.connect(self._on_status_signal)
            self.set_speaking_signal.connect(self._on_speaking_signal)

        def _on_status_signal(self, text: str, state: str):
            """Thread-safe avatar state update slot."""
            self.avatar_canvas.set_state(state)

        def _on_speaking_signal(self, speaking: bool):
            """Thread-safe speaking lip-sync toggle slot."""
            self.avatar_canvas.set_speaking(speaking)

        def set_status(self, text: str, state: str = "idle"):
            """External helper method to emit status update."""
            self.set_status_signal.emit(text, state)

        def set_speaking(self, speaking: bool):
            """External helper method to emit speaking lip-sync update."""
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
