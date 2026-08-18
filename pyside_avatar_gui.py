# pyside_avatar_gui.py
"""
Modern PySide6 / Qt 2D Human Face Avatar AI GUI for Delta Assistant.
Features:
  - Translucent frameless floating window (Always-on-Top, draggable).
  - 60 FPS GPU-accelerated QPainter 2D Human Face Avatar (Idle, Listening, Thinking, Speaking).
  - High-res 2D Human AI Portrait with animated facial aura & mouth lip-sync audio wave equalizer.
  - Floating status bar with quick action controls (Vision, Voice Calibration, Close).
  - Thread-safe Qt Signals for background voice thread communication.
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
    from PySide6.QtWidgets import (
        QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
        QGraphicsDropShadowEffect
    )
    HAS_PYSIDE = True
except ImportError:
    try:
        from PyQt5.QtCore import Qt, QTimer, QPoint, pyqtSignal as Signal, QRectF, QPointF
        from PyQt5.QtGui import (
            QPainter, QColor, QPen, QBrush, QFont, QRadialGradient, QLinearGradient, 
            QPainterPath, QPixmap, QImage
        )
        from PyQt5.QtWidgets import (
            QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
            QGraphicsDropShadowEffect
        )
        HAS_PYSIDE = True
    except ImportError:
        HAS_PYSIDE = False

logger = logging.getLogger("pyside_avatar_gui")


if HAS_PYSIDE:
    class AvatarCanvasWidget(QWidget):
        """60 FPS QPainter 2D Human Face AI Avatar Canvas."""
        def __init__(self, parent=None):
            super().__init__(parent)
            self.setMinimumSize(220, 220)
            
            self.state = "idle"  # idle, listening, thinking, speaking
            self.is_speaking = False
            self.phase = 0.0
            
            # Animation state variables
            self.eye_open_ratio = 1.0
            self.blink_timer = 0
            self.pulse_scale = 1.0
            self.wave_amplitudes = [0.0] * 10
            
            # Load Human AI Avatar Texture Asset
            avatar_path = os.path.join(os.path.dirname(__file__), "assets", "human_avatar.jpg")
            self.human_pixmap = None
            if os.path.exists(avatar_path):
                raw_pixmap = QPixmap(avatar_path)
                if not raw_pixmap.isNull():
                    self.human_pixmap = raw_pixmap
                    logger.info("👤 Loaded 2D Human Face AI Avatar asset.")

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
            
            # Eye blink calculation
            self.blink_timer += 1
            if self.blink_timer > 160:
                self.eye_open_ratio -= 0.2
                if self.eye_open_ratio <= 0.0:
                    self.eye_open_ratio = 0.0
                    self.blink_timer = 0
            elif self.eye_open_ratio < 1.0:
                self.eye_open_ratio += 0.25
                if self.eye_open_ratio > 1.0:
                    self.eye_open_ratio = 1.0

            # Subtle breathing motion for human avatar
            self.pulse_scale = 1.0 + 0.03 * math.sin(self.phase * 0.8)

            # Waveform amplitudes for mouth speech lip-sync animation
            if self.is_speaking or self.state == "speaking":
                for i in range(len(self.wave_amplitudes)):
                    target = random.uniform(12, 38)
                    self.wave_amplitudes[i] += (target - self.wave_amplitudes[i]) * 0.35
            else:
                for i in range(len(self.wave_amplitudes)):
                    self.wave_amplitudes[i] *= 0.75

            self.update()

        def paintEvent(self, event):
            """Render 2D Human Face AI Avatar with GPU QPainter."""
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)

            w, h = self.width(), self.height()
            center_x, center_y = w / 2.0, h / 2.0
            face_radius = min(w, h) * 0.38

            # ── 1. Background Halo Aura ─────────────────────────────────────────
            glow_grad = QRadialGradient(center_x, center_y, face_radius * 1.6)
            if self.state == "listening":
                glow_grad.setColorAt(0.0, QColor(56, 189, 248, 170))  # Cyan
                glow_grad.setColorAt(0.6, QColor(139, 92, 246, 90))   # Purple
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            elif self.state == "thinking":
                glow_grad.setColorAt(0.0, QColor(168, 85, 247, 190))  # Violet
                glow_grad.setColorAt(0.6, QColor(236, 72, 153, 100))  # Pink
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            elif self.state == "speaking" or self.is_speaking:
                glow_grad.setColorAt(0.0, QColor(16, 185, 129, 190))  # Emerald Green
                glow_grad.setColorAt(0.6, QColor(6, 182, 212, 100))   # Cyan
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            else:  # Idle
                glow_grad.setColorAt(0.0, QColor(14, 165, 233, 130))  # Sky Blue
                glow_grad.setColorAt(0.7, QColor(99, 102, 241, 60))   # Indigo
                glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))

            painter.setBrush(QBrush(glow_grad))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(center_x, center_y), face_radius * 1.55, face_radius * 1.55)

            # ── 2. Rotating Holographic Data Rings ─────────────────────────────
            painter.save()
            painter.translate(center_x, center_y)

            # Ring 1
            painter.save()
            painter.rotate(self.phase * 35 if self.state == "thinking" else self.phase * 12)
            ring_pen1 = QPen(QColor(56, 189, 248, 160), 2.0, Qt.DashLine)
            painter.setPen(ring_pen1)
            painter.drawEllipse(QPointF(0, 0), face_radius * 1.25, face_radius * 1.15)
            painter.restore()

            # Ring 2
            painter.save()
            painter.rotate(-self.phase * 25)
            ring_pen2 = QPen(QColor(168, 85, 247, 140), 1.5, Qt.DotLine)
            painter.setPen(ring_pen2)
            painter.drawEllipse(QPointF(0, 0), face_radius * 1.15, face_radius * 1.25)
            painter.restore()

            painter.restore()

            # ── 3. Render 2D Human AI Face Portrait ────────────────────────────
            portrait_r = face_radius * self.pulse_scale
            portrait_rect = QRectF(center_x - portrait_r, center_y - portrait_r, portrait_r * 2, portrait_r * 2)

            if self.human_pixmap and not self.human_pixmap.isNull():
                # Clip into rounded circle portrait frame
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

                # Glowing Border Ring
                border_pen = QPen(QColor(56, 189, 248, 220), 2.5)
                painter.setPen(border_pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(portrait_rect)
            else:
                # Procedural 2D Human Vector Face Fallback
                self._draw_procedural_human_face(painter, center_x, center_y, portrait_r)

            # ── 4. Animated Human Eye Blink Overlay ───────────────────────────
            if self.eye_open_ratio < 0.8:
                eye_y = center_y - portrait_r * 0.12
                eye_w = portrait_r * 0.28
                eye_gap = portrait_r * 0.36

                painter.setPen(QPen(QColor(15, 23, 42, 230), 4, Qt.SolidLine, Qt.RoundCap))
                # Left Eye Lid
                painter.drawLine(QPointF(center_x - eye_gap / 2 - eye_w / 2, eye_y), QPointF(center_x - eye_gap / 2 + eye_w / 2, eye_y))
                # Right Eye Lid
                painter.drawLine(QPointF(center_x + eye_gap / 2 - eye_w / 2, eye_y), QPointF(center_x + eye_gap / 2 + eye_w / 2, eye_y))

            # ── 5. Reactive Mouth Lip-Sync Equalizer (Speaking State) ─────────
            if self.is_speaking or self.state == "speaking":
                painter.setPen(QPen(QColor(56, 189, 248, 230), 2.5, Qt.SolidLine, Qt.RoundCap))
                num_bars = len(self.wave_amplitudes)
                bar_spacing = 7
                start_x = center_x - ((num_bars * bar_spacing) / 2)
                mouth_y = center_y + portrait_r * 0.38

                for i, amp in enumerate(self.wave_amplitudes):
                    bx = start_x + (i * bar_spacing)
                    painter.drawLine(QPointF(bx, mouth_y - amp / 2), QPointF(bx, mouth_y + amp / 2))

        def _draw_procedural_human_face(self, painter: QPainter, cx: float, cy: float, radius: float):
            """Procedural 2D Human Vector Face drawing if portrait image is missing."""
            # Head Oval
            head_rect = QRectF(cx - radius * 0.75, cy - radius * 0.95, radius * 1.5, radius * 1.9)
            head_grad = QLinearGradient(cx, cy - radius, cx, cy + radius)
            head_grad.setColorAt(0.0, QColor(254, 215, 170))  # Skin tone
            head_grad.setColorAt(1.0, QColor(251, 146, 60))
            painter.setBrush(QBrush(head_grad))
            painter.setPen(QPen(QColor(56, 189, 248, 180), 2))
            painter.drawEllipse(head_rect)

            # Hair Silhouette
            hair_path = QPainterPath()
            hair_path.moveTo(cx - radius * 0.75, cy - radius * 0.3)
            hair_path.cubicTo(cx - radius * 0.8, cy - radius * 1.2, cx + radius * 0.8, cy - radius * 1.2, cx + radius * 0.75, cy - radius * 0.3)
            painter.setBrush(QBrush(QColor(15, 23, 42)))
            painter.drawPath(hair_path)

            # Eyes
            eye_y = cy - radius * 0.15
            eye_w = radius * 0.22
            eye_gap = radius * 0.4
            painter.setBrush(QBrush(QColor(56, 189, 248)))
            painter.drawEllipse(QPointF(cx - eye_gap / 2, eye_y), eye_w / 2, eye_w / 2)
            painter.drawEllipse(QPointF(cx + eye_gap / 2, eye_y), eye_w / 2, eye_w / 2)

            # Lips / Mouth
            mouth_y = cy + radius * 0.4
            painter.setPen(QPen(QColor(239, 68, 68), 3, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(cx - radius * 0.25, mouth_y), QPointF(cx + radius * 0.25, mouth_y))


    class PySideAvatarGUI(QWidget):
        """Frameless Translucent Floating 2D Human Face Avatar AI Window."""
        set_status_signal = Signal(str, str)     # (status_text, state_mode)
        set_speaking_signal = Signal(bool)       # (is_speaking)

        def __init__(self):
            super().__init__()
            self._drag_pos = QPoint()
            
            # Frameless Translucent Window Properties
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setMinimumSize(290, 310)
            self.resize(320, 340)
            
            # Position prominently on bottom-right of primary display
            try:
                screen = QApplication.primaryScreen()
                if screen:
                    screen_geo = screen.availableGeometry()
                    self.move(max(50, screen_geo.width() - 360), max(50, screen_geo.height() - 390))
                else:
                    self.move(400, 300)
            except Exception:
                self.move(400, 300)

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
                    background-color: rgba(15, 23, 42, 0.94);
                    border: 1.5px solid rgba(56, 189, 248, 0.45);
                    border-radius: 22px;
                }
            """)

            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(30)
            shadow.setColor(QColor(0, 0, 0, 200))
            shadow.setOffset(0, 8)
            card.setGraphicsEffect(shadow)

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 12, 12, 12)
            card_layout.setSpacing(8)

            # Header / Drag Handle Bar
            header_layout = QHBoxLayout()
            header_layout.setContentsMargins(4, 0, 4, 0)
            
            title_lbl = QLabel("😊 DELTA — Casual Human AI Companion", card)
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
                    background-color: rgba(239, 68, 68, 0.85);
                    color: white;
                }
            """)
            close_btn.clicked.connect(self.close)

            header_layout.addWidget(title_lbl)
            header_layout.addStretch()
            header_layout.addWidget(close_btn)

            # 2D Human Face Avatar Canvas Widget
            self.avatar_canvas = AvatarCanvasWidget(card)

            # Status Badge Label
            self.status_lbl = QLabel("🟢 Delta Active — Listening...", card)
            self.status_lbl.setAlignment(Qt.AlignCenter)
            self.status_lbl.setStyleSheet("""
                QLabel {
                    color: #E2E8F0;
                    font-size: 11px;
                    font-weight: 600;
                    background-color: rgba(30, 41, 59, 0.85);
                    border: 1px solid rgba(56, 189, 248, 0.25);
                    border-radius: 10px;
                    padding: 5px 8px;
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
