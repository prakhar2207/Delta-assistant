# floating_avatar_ui.py
"""
High-Tech Floating Status Widget HUD for Delta AI Assistant.

Features:
  - 100% visible dark glassmorphism card (240x64 px) with rounded corners & cyan glow border.
  - Positioned at Top-Right of screen (sw - 260, y = 30) — above all taskbars and windows.
  - Left side: 44px animated glowing circular wave orb (Idle breathe, Listening green, Speaking wave).
  - Right side: Dynamic status text ("DELTA AI", "Standby", "Listening...", "Speaking...").
  - Native 60 FPS main-thread Tkinter timer.
  - Click & Drag anywhere to reposition.
"""
import tkinter as tk
import math
import threading
import time

WIDTH  = 240
HEIGHT = 64
ANIM_FPS = 60
ANIM_INTERVAL = int(1000 / ANIM_FPS) # ~16 ms per frame


class FloatingCircularWaveHUD(tk.Tk):

    def __init__(self):
        super().__init__()

        # Frameless window, stays on top of all applications
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.config(bg="#020617")  # Very dark slate navy

        # Default position: Top-Right of screen (30px from top, 260px from right)
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self._win_x = max(20, sw - WIDTH - 30)
        self._win_y = 30
        self.geometry(f"{WIDTH}x{HEIGHT}+{self._win_x}+{self._win_y}")

        # Main canvas
        self.canvas = tk.Canvas(
            self,
            width=WIDTH,
            height=HEIGHT,
            bg="#0F172A",
            highlightthickness=2,
            highlightbackground="#0284C7",  # Bright cyan border
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # Drag bindings
        self.canvas.bind("<ButtonPress-1>",  self._drag_start)
        self.canvas.bind("<B1-Motion>",      self._drag_motion)
        self._drag_ox = 0
        self._drag_oy = 0

        # State flags
        self.is_speaking     = False
        self.is_listening    = False
        self.is_unauthorized = False

        # Animation state
        self._anim_t    = 0.0
        self._intensity = 0.0
        self._cur_r     = 18.0

        # Build visual elements
        self._build_elements()
        self._redraw()

        # Force window display & topmost ordering
        self.deiconify()
        self.lift()
        self.focus_force()

        # Main-thread animation tick (60 FPS)
        self.after(ANIM_INTERVAL, self._anim_tick)

    # ── Public Thread-Safe State Setters ──────────────────────────────────────

    def set_speaking(self, speaking: bool):
        if threading.current_thread() is not threading.main_thread():
            self.after(0, lambda: self.set_speaking(speaking))
            return
        self.is_speaking = speaking

    def set_listening(self, listening: bool):
        if threading.current_thread() is not threading.main_thread():
            self.after(0, lambda: self.set_listening(listening))
            return
        self.is_listening = listening

    def set_unauthorized(self, unauthorized: bool):
        if threading.current_thread() is not threading.main_thread():
            self.after(0, lambda: self.set_unauthorized(unauthorized))
            return
        self.is_unauthorized = unauthorized
        if unauthorized:
            self.after(2500, lambda: self.set_unauthorized(False))

    # ── Element Builder ───────────────────────────────────────────────────────

    def _build_elements(self):
        # Orb center coordinates (Left side of card)
        cx = 36
        cy = HEIGHT // 2

        # Glowing outer ring
        self._ring = self.canvas.create_oval(cx - 24, cy - 24, cx + 24, cy + 24,
            outline="#38BDF8", width=2)

        # Main central orb
        self._orb = self.canvas.create_oval(cx - 18, cy - 18, cx + 18, cy + 18,
            fill="#0EA5E9", outline="#7DD3FC", width=2)

        # Center pulse dot
        self._dot = self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5,
            fill="#F0F9FF", outline="")

        # Title text header
        self._title = self.canvas.create_text(74, 22, text="DELTA AI",
            font=("Segoe UI", 11, "bold"), fill="#38BDF8", anchor="w")

        # Status text detail
        self._status = self.canvas.create_text(74, 42, text="● Standby",
            font=("Segoe UI", 9), fill="#94A3B8", anchor="w")

    # ── Native Animation Loop ─────────────────────────────────────────────────

    def _anim_tick(self):
        try:
            self._anim_t += 0.08

            target_intensity = 1.0 if (self.is_speaking or self.is_unauthorized) else 0.0
            self._intensity += (target_intensity - self._intensity) * 0.12

            target_r = 22.0 if self.is_speaking else 18.0
            self._cur_r += (target_r - self._cur_r) * 0.15

            self._redraw()
        except Exception:
            pass
        finally:
            self.after(ANIM_INTERVAL, self._anim_tick)

    def _redraw(self):
        try:
            t         = self._anim_t
            intensity = self._intensity
            r         = self._cur_r
            cx        = 36
            cy        = HEIGHT // 2

            # Determine colors & status text based on state
            if self.is_unauthorized:
                orb_col  = "#EF4444"
                ring_col = "#F87171"
                status_str  = "● Access Denied"
                status_col  = "#F87171"
            elif self.is_speaking:
                orb_col  = "#3B82F6"
                ring_col = "#60A5FA"
                status_str  = "🔊 Speaking..."
                status_col  = "#60A5FA"
            elif self.is_listening:
                orb_col  = "#10B981"
                ring_col = "#34D399"
                status_str  = "🎙️ Listening..."
                status_col  = "#34D399"
            else:
                orb_col  = "#0EA5E9"
                ring_col = "#38BDF8"
                status_str  = "● Active (Say 'Hey Delta')"
                status_col  = "#94A3B8"

            # Idle pulse breathe
            pulse = math.sin(t * 1.5) * 2.0
            eff_r = r + pulse

            # Update orb & ring
            self.canvas.coords(self._orb, cx - eff_r, cy - eff_r, cx + eff_r, cy + eff_r)
            self.canvas.itemconfig(self._orb, fill=orb_col, outline=ring_col)

            ring_r = eff_r + 5 + math.sin(t * 2.5) * 3
            self.canvas.coords(self._ring, cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r)
            self.canvas.itemconfig(self._ring, outline=ring_col)

            # Update status text
            self.canvas.itemconfig(self._status, text=status_str, fill=status_col)

        except Exception:
            pass

    # ── Drag Functions ────────────────────────────────────────────────────────

    def _drag_start(self, event):
        self._drag_ox = event.x
        self._drag_oy = event.y

    def _drag_motion(self, event):
        x = self.winfo_x() + (event.x - self._drag_ox)
        y = self.winfo_y() + (event.y - self._drag_oy)
        self.geometry(f"+{x}+{y}")
