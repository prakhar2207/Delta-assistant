# minimal_tts.py
"""
Ultra-Natural Speech Synthesis Engine for Delta AI Assistant.
Primary: Microsoft Edge Neural Voice (en-US-AriaNeural) — 100% human-sounding, expressive.
Secondary: Native Windows SAPI5 via win32com.
Fallback: gTTS + pygame.
"""
import os
import tempfile
import threading
import time
import asyncio

class MinimalTTS:
    def __init__(self):
        self.is_speaking = False
        self._stop_requested = False
        self.voice_name = "en-US-AriaNeural"  # Ultra-natural, human-sounding neural voice
        
    def stop(self):
        """FR-2.2 Instant Halting (Barge-In): Immediately stop audio output playback."""
        self._stop_requested = True
        try:
            import pygame
            if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
                print("[TTS] 🛑 BARGE-IN: Audio playback halted immediately.")
        except Exception as e:
            print(f"[TTS] Stop error: {e}")

    def speak(self, text: str, avatar=None, on_complete=None):
        """Speak text asynchronously using ultra-natural neural voice."""
        if not text or not text.strip():
            if on_complete:
                if avatar and hasattr(avatar, 'after'):
                    avatar.after(0, on_complete)
                else:
                    on_complete()
            return False

        if self.is_speaking:
            print("[TTS] Already speaking, queuing...")
            if on_complete:
                if avatar and hasattr(avatar, 'after'):
                    avatar.after(0, on_complete)
                else:
                    on_complete()
            return False
            
        self.is_speaking = True
        self._stop_requested = False
        
        def tts_worker():
            try:
                print(f"[TTS] Speaking: '{text}'")
                
                if avatar and hasattr(avatar, 'set_speaking'):
                    avatar.set_speaking(True)

                spoken = False

                # ── Strategy 1: Microsoft Edge Neural TTS (Ultra-natural Human Voice) ──
                try:
                    import edge_tts
                    import pygame

                    if not pygame.mixer.get_init():
                        pygame.mixer.init()

                    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
                        temp_path = f.name

                    async def _gen_audio():
                        c = edge_tts.Communicate(text, self.voice_name)
                        await c.save(temp_path)

                    asyncio.run(_gen_audio())

                    pygame.mixer.music.load(temp_path)
                    pygame.mixer.music.play()

                    while pygame.mixer.music.get_busy():
                        if self._stop_requested:
                            pygame.mixer.music.stop()
                            print("[TTS] 🛑 Audio halted mid-utterance by user barge-in.")
                            break
                        time.sleep(0.02)

                    try:
                        pygame.mixer.music.unload()
                        os.unlink(temp_path)
                    except Exception:
                        pass

                    spoken = True
                except Exception as ex1:
                    print(f"[TTS] Edge Neural TTS failed ({ex1}), falling back to SAPI5...")

                # ── Strategy 2: Native Windows SAPI5 via win32com ─────────────
                if not spoken:
                    try:
                        import pythoncom
                        import win32com.client
                        pythoncom.CoInitialize()
                        speaker = win32com.client.Dispatch("SAPI.SpVoice")
                        speaker.Rate = 1
                        speaker.Speak(text)
                        spoken = True
                    except Exception as ex2:
                        print(f"[TTS] SAPI5 failed ({ex2}), falling back to gTTS...")

                # ── Strategy 3: gTTS Fallback ──────────────────────────────────
                if not spoken:
                    try:
                        import pygame
                        from gtts import gTTS
                        if not pygame.mixer.get_init():
                            pygame.mixer.init()
                        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
                            temp_path = f.name
                        
                        tts = gTTS(text=text, lang='en')
                        tts.save(temp_path)
                        
                        pygame.mixer.music.load(temp_path)
                        pygame.mixer.music.play()
                        
                        while pygame.mixer.music.get_busy():
                            time.sleep(0.05)
                        
                        try:
                            pygame.mixer.music.unload()
                            os.unlink(temp_path)
                        except Exception:
                            pass
                    except Exception as ex3:
                        print(f"[TTS] gTTS fallback failed: {ex3}")

                print("[TTS] Finished speaking")
                
            except Exception as e:
                print(f"[TTS] Error in speech execution: {e}")
            finally:
                if avatar and hasattr(avatar, 'set_speaking'):
                    avatar.set_speaking(False)
                
                self.is_speaking = False
                
                if on_complete:
                    if avatar and hasattr(avatar, 'after'):
                        avatar.after(0, on_complete)
                    else:
                        on_complete()
        
        threading.Thread(target=tts_worker, daemon=True).start()
        return True

minimal_tts = MinimalTTS()