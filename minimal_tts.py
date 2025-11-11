# minimal_tts.py
import os
import tempfile
import threading
from gtts import gTTS
import pygame
import time

pygame.mixer.init()

class MinimalTTS:
    def __init__(self):
        self.is_speaking = False
        
    def speak(self, text, avatar=None, on_complete=None):
        """Simple reliable TTS"""
        if self.is_speaking:
            print("[TTS] Already speaking, queuing...")
            # Queue the speech by calling on_complete immediately
            if on_complete:
                on_complete()
            return False
            
        self.is_speaking = True
        
        def tts_worker():
            try:
                print(f"[TTS] Speaking: '{text}'")
                
                # Generate audio
                with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
                    temp_path = f.name
                
                tts = gTTS(text=text, lang='en')
                tts.save(temp_path)
                
                # Start animation
                if avatar and hasattr(avatar, 'set_speaking'):
                    avatar.set_speaking(True)
                
                # Play audio
                pygame.mixer.music.load(temp_path)
                pygame.mixer.music.play()
                
                # Wait for completion
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                
                print("[TTS] Finished speaking")
                
            except Exception as e:
                print(f"[TTS] Error: {e}")
            finally:
                # Cleanup
                try:
                    os.unlink(temp_path)
                except:
                    pass
                
                # Stop animation
                if avatar and hasattr(avatar, 'set_speaking'):
                    avatar.set_speaking(False)
                
                self.is_speaking = False
                
                # Callback
                if on_complete:
                    on_complete()
        
        threading.Thread(target=tts_worker, daemon=True).start()
        return True

minimal_tts = MinimalTTS()