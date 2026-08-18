# smooth_avatar.py
import tkinter as tk
import math
import threading
import time
import random

class SmoothVoiceWaveAvatar:
    def __init__(self, parent, width=300, height=300):
        self.parent = parent
        self.width = width
        self.height = height
        self.center_x = width // 2
        self.center_y = height // 2
        
        # Create canvas
        self.canvas = tk.Canvas(
            parent, 
            width=width, 
            height=height, 
            bg="#0a0a0a",
            highlightthickness=0,
            relief='flat'
        )
        self.canvas.pack(pady=10)
        
        # Animation state with thread safety
        self.is_speaking = False
        self.animation_thread = None
        self.stop_animation = threading.Event()
        
        # Smooth animation values
        self.animation_values = {
            'intensity': 0.0,
            'time': 0.0,
            'smooth_intensity': 0.0
        }
        
        # Create visual elements
        self._create_smooth_elements()
        
        print("[Avatar] Smooth voice wave avatar created")
    
    def _create_smooth_elements(self):
        """Create smooth visual elements"""
        # Central orb with multiple layers for smoothness
        self.central_orb = self.canvas.create_oval(
            self.center_x - 35,
            self.center_y - 35,
            self.center_x + 35,
            self.center_y + 35,
            fill="#00ffaa",
            outline="",
            width=0
        )
        
        # Multiple glow layers for smooth pulsing
        self.glow_layers = []
        for i in range(3):
            glow = self.canvas.create_oval(
                self.center_x - 40 - i*5,
                self.center_y - 40 - i*5,
                self.center_x + 40 + i*5,
                self.center_y + 40 + i*5,
                fill="",
                outline="#00ffaa",
                width=3 - i
            )
            self.glow_layers.append(glow)
        
        # Smooth wave bars
        self._create_smooth_waves()
        
        # Status text
        self.status_text = self.canvas.create_text(
            self.center_x, 
            self.center_y,
            text="Ready",
            fill="#ffffff",
            font=("Arial", 9, "bold"),
            justify="center"
        )
    
    def _create_smooth_waves(self):
        """Create smooth animated waves"""
        num_waves = 16  # More waves for smoother appearance
        self.waves = []
        
        for i in range(num_waves):
            angle = 2 * math.pi * i / num_waves
            
            wave = {
                'id': self.canvas.create_rectangle(0, 0, 0, 0, 
                                                 fill="#00ffaa", 
                                                 outline=""),
                'angle': angle,
                'base_radius': 60,
                'phase': random.uniform(0, 2 * math.pi),
                'frequency': random.uniform(6, 10),  # Different frequencies
                'amplitude': random.uniform(15, 25)
            }
            self.waves.append(wave)
    
    def set_speaking(self, speaking):
        """Start or stop speaking animation smoothly"""
        if speaking == self.is_speaking:
            return
        
        self.is_speaking = speaking
        
        if speaking:
            # Start smooth animation
            self.stop_animation.clear()
            self.canvas.itemconfig(self.status_text, text="Speaking", fill="#00ffaa")
            
            # Start animation thread
            self.animation_thread = threading.Thread(
                target=self._smooth_animation_loop, 
                daemon=True
            )
            self.animation_thread.start()
            
        else:
            # Stop animation smoothly
            self.stop_animation.set()
            if self.animation_thread and self.animation_thread.is_alive():
                self.animation_thread.join(timeout=1.0)
            self._smooth_reset()
    
    def _smooth_animation_loop(self):
        """Smooth animation loop with gradual changes"""
        start_time = time.time()
        last_time = start_time
        
        while self.is_speaking and not self.stop_animation.is_set():
            current_time = time.time()
            delta_time = current_time - last_time
            last_time = current_time
            
            elapsed = current_time - start_time
            
            # Smooth intensity calculation with multiple frequencies
            base_wave = 0.5 + 0.3 * math.sin(elapsed * 5)
            fast_wave = 0.2 * math.sin(elapsed * 15)
            slow_wave = 0.1 * math.sin(elapsed * 2)
            
            raw_intensity = base_wave + fast_wave + slow_wave
            raw_intensity = max(0.2, min(1.0, raw_intensity))
            
            # Smooth intensity changes
            self.animation_values['smooth_intensity'] = (
                0.7 * self.animation_values['smooth_intensity'] + 
                0.3 * raw_intensity
            )
            
            self.animation_values['time'] = elapsed
            self.animation_values['intensity'] = raw_intensity
            
            # Update animation in main thread
            self.parent.after(0, self._update_smooth_animation)
            
            time.sleep(0.033)  # Consistent 30 FPS
    
    def _update_smooth_animation(self):
        """Update all animations smoothly"""
        intensity = self.animation_values['smooth_intensity']
        elapsed = self.animation_values['time']
        
        self._update_central_orb(intensity, elapsed)
        self._update_smooth_waves(intensity, elapsed)
    
    def _update_central_orb(self, intensity, elapsed):
        """Smooth central orb animation"""
        # Smooth pulsing
        pulse_base = 35
        pulse_variation = 10
        current_size = pulse_base + pulse_variation * intensity
        
        self.canvas.coords(
            self.central_orb,
            self.center_x - current_size,
            self.center_y - current_size,
            self.center_x + current_size,
            self.center_y + current_size
        )
        
        # Smooth glow animation
        for i, glow in enumerate(self.glow_layers):
            glow_size = 40 + i*5 + 15 * intensity * (0.8 + 0.2 * math.sin(elapsed * 3 + i))
            self.canvas.coords(
                glow,
                self.center_x - glow_size,
                self.center_y - glow_size,
                self.center_x + glow_size,
                self.center_y + glow_size
            )
            
            # Fade glow layers
            alpha = int(100 + 155 * intensity * (0.5 + 0.5 * math.sin(elapsed * 2 + i)))
            color = f"#00ff{alpha:02x}"
            self.canvas.itemconfig(glow, outline=color)
    
    def _update_smooth_waves(self, intensity, elapsed):
        """Update waves with smooth, natural motion"""
        for wave in self.waves:
            # Calculate wave height with smooth variations
            phase = wave['phase'] + elapsed * wave['frequency']
            wave_height = wave['amplitude'] * intensity * (0.7 + 0.3 * math.sin(phase))
            
            angle = wave['angle']
            base_radius = wave['base_radius']
            
            # Start position
            start_x = self.center_x + base_radius * math.cos(angle)
            start_y = self.center_y + base_radius * math.sin(angle)
            
            # End position (wave tip)
            end_x = start_x + wave_height * math.cos(angle)
            end_y = start_y + wave_height * math.sin(angle)
            
            # Wave width varies with intensity
            wave_width = 3 + 2 * intensity
            
            # Update wave
            self.canvas.coords(
                wave['id'],
                start_x - wave_width/2 * math.sin(angle),
                start_y + wave_width/2 * math.cos(angle),
                end_x - wave_width/2 * math.sin(angle),
                end_y + wave_width/2 * math.cos(angle)
            )
            
            # Smooth color variation
            green_intensity = int(128 + 127 * intensity * (0.8 + 0.2 * math.sin(phase)))
            color = f"#00{green_intensity:02x}aa"
            self.canvas.itemconfig(wave['id'], fill=color)
    
    def _smooth_reset(self):
        """Smooth reset to idle state"""
        # Reset central orb
        self.canvas.coords(
            self.central_orb,
            self.center_x - 35,
            self.center_y - 35,
            self.center_x + 35,
            self.center_y + 35
        )
        
        # Reset glow layers
        for i, glow in enumerate(self.glow_layers):
            self.canvas.coords(
                glow,
                self.center_x - 40 - i*5,
                self.center_y - 40 - i*5,
                self.center_x + 40 + i*5,
                self.center_y + 40 + i*5
            )
            self.canvas.itemconfig(glow, outline="#00ffaa")
        
        # Hide waves
        for wave in self.waves:
            self.canvas.coords(wave['id'], 0, 0, 0, 0)
        
        # Reset status
        self.canvas.itemconfig(self.status_text, text="Ready", fill="#ffffff")
    
    def set_emotion(self, emotion):
        """Set emotional state"""
        emotion_colors = {
            "neutral": "#00ffaa",
            "thinking": "#ffaa00",
            "excited": "#ff4444", 
            "sad": "#4444ff",
            "happy": "#00ff88"
        }
        
        color = emotion_colors.get(emotion, "#00ffaa")
        
        self.canvas.itemconfig(self.central_orb, fill=color)
        for glow in self.glow_layers:
            self.canvas.itemconfig(glow, outline=color)
        
        status_texts = {
            "neutral": "Ready",
            "thinking": "Thinking...",
            "excited": "Excited!",
            "sad": "Listening",
            "happy": "Happy!"
        }
        status = status_texts.get(emotion, "Ready")
        self.canvas.itemconfig(self.status_text, text=status, fill="#ffffff")
    
    def flash_emotion(self, emotion, duration=1.0):
        """Temporarily show an emotion"""
        original_color = self.canvas.itemcget(self.central_orb, "fill")
        original_text = self.canvas.itemcget(self.status_text, "text")
        
        self.set_emotion(emotion)
        
        def reset():
            self.canvas.itemconfig(self.central_orb, fill=original_color)
            for glow in self.glow_layers:
                self.canvas.itemconfig(glow, outline=original_color)
            self.canvas.itemconfig(self.status_text, text=original_text, fill="#ffffff")
        
        self.parent.after(int(duration * 1000), reset)