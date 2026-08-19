# main.py — Pure Voice Autonomous Delta AI Assistant (Floating Wave HUD)
import os
import time
import queue
import logging
import threading
import sounddevice as sd

from assistant_brain import DeltaBrain
from minimal_tts import minimal_tts
from wake_word import WakeWordDetector
from command_listener import ImprovedListener
from speaker_verification import SpeakerVerifier
from floating_avatar_ui import FloatingCircularWaveHUD
from plugins.email_plugin import CURRENT_EMAIL_DRAFT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DeltaAssistant")

VOSK_WAKE_WORD_MODEL_PATH = os.path.join("model", "vosk-model-en-us-daanzu-20200905-lgraph")
VOSK_COMMAND_MODEL_PATH = os.path.join("model", "vosk-model-en-us-0.22")

class AutonomousDeltaVoiceApp:
    def __init__(self):
        # Create minimal floating circular wave HUD
        self.hud = FloatingCircularWaveHUD()
        
        # System State
        self.session_active = False
        self.session_timeout = 180  # 3 minutes
        self.last_activity_time = time.time()
        self.shutdown_requested = False
        
        # Module instances
        self.verifier = SpeakerVerifier()
        self.brain = None
        self.wake_detector = None
        self.listener = None
        
        self.command_queue = queue.Queue()
        
        # Delayed Initialization of Heavy AI Models
        self.hud.after(100, self._delayed_init)
        
        # Timers
        self.hud.after(100, self._process_command_queue)
        self.hud.after(1000, self._session_monitor)

    def _delayed_init(self):
        """Kick off heavy AI model loading in a background thread so the HUD stays responsive."""
        def init_worker():
            logger.info("⚙️ Initializing offline brain & open-source speech models (background)...")
            try:
                self.brain = DeltaBrain()
                logger.info("🧠 Brain loaded with plugins.")

                # Start wake word listener thread
                if os.path.exists(VOSK_WAKE_WORD_MODEL_PATH):
                    try:
                        self.wake_detector = WakeWordDetector(
                            model_path=VOSK_WAKE_WORD_MODEL_PATH,
                            keywords=["hey delta", "delta"],
                            callback=self._on_wake_detected
                        )
                        self.wake_detector.start()
                        logger.info("🎧 Vosk Wake-Word Listener Active ('Hey Delta').")
                    except RuntimeError as e:
                        logger.error(f"Audio device error: {e}")
                        minimal_tts.speak(
                            "Warning: Could not access your microphone. Please close any app using it and restart Delta.",
                            avatar=self.hud
                        )
                else:
                    logger.warning("⚠️ Vosk wake model folder missing under model/.")

                self.listener = ImprovedListener()

                # Voice greeting on startup – runs on UI thread via after to avoid race
                from setup_wizard import get_user_config
                cfg = get_user_config()
                user_name = cfg.get("user_name", "Prakhar")
                self.hud.after(0, lambda: minimal_tts.speak(
                    f"Hello {user_name}! Delta Voice Assistant active in background.",
                    avatar=self.hud
                ))
            except Exception as e:
                logger.error(f"Error during system initialization: {e}")

        threading.Thread(target=init_worker, daemon=True).start()

    def _on_wake_detected(self, phrase: str):
        logger.info(f"⚡ Wake word detected: '{phrase}'")
        if self.wake_detector:
            try:
                self.wake_detector.stop()  # Release mic for command listener
            except Exception:
                pass
        self.hud.after(0, self._start_session)

    def _start_session(self):
        if self.session_active:
            self.last_activity_time = time.time()
            return
            
        self.session_active = True
        self.last_activity_time = time.time()
        self.hud.set_listening(True)
        logger.info("🟢 Session started! Delta is listening...")
        
        from setup_wizard import get_user_config
        cfg = get_user_config()
        user_name = cfg.get("user_name", "Prakhar")
        
        # Greet user via voice personally
        minimal_tts.speak(f"Hello {user_name}! How can I help you?", avatar=self.hud, on_complete=lambda: self.hud.after(100, self._listen_for_command))

    def _listen_for_command(self):
        if not self.session_active or self.shutdown_requested:
            self.hud.set_listening(False)
            return
            
        def listen_worker():
            if self.listener:
                self.hud.after(0, lambda: self.hud.set_listening(True))
                text, conf = self.listener.listen_for_command()
                if text:
                    self.command_queue.put(text)
                else:
                    # If nothing heard after listening window, cycle or end session
                    self.hud.after(300, self._listen_for_command)
                    
        threading.Thread(target=listen_worker, daemon=True).start()

    def _process_command_queue(self):
        try:
            while not self.command_queue.empty():
                text = self.command_queue.get_nowait()
                self.last_activity_time = time.time()
                logger.info(f"🗣️ User: '{text}'")
                
                # Check for goodbye/exit
                if any(w in text.lower() for w in ["goodbye", "bye", "exit", "quit"]):
                    logger.info("👋 Ending session...")
                    minimal_tts.speak("Goodbye! Have a great day!", avatar=self.hud, on_complete=self._end_session)
                    break
                    
                # Process intent via Brain
                if self.brain:
                    response = self.brain.process_input(text)
                    logger.info(f"🤖 Delta: {response}")
                    
                    # Speak response via voice & update wave HUD
                    minimal_tts.speak(
                        response, 
                        avatar=self.hud, 
                        on_complete=lambda: self.hud.after(400, self._listen_for_command)
                    )
        except Exception as e:
            logger.error(f"Error processing command queue: {e}")
            
        self.hud.after(200, self._process_command_queue)

    def _end_session(self):
        self.session_active = False
        self.hud.set_listening(False)
        self.hud.set_speaking(False)
        if self.wake_detector:
            try:
                self.wake_detector.start()  # Re-acquire mic for wake word
            except Exception as e:
                logger.error(f"Failed to restart wake word listener: {e}")

    def _session_monitor(self):
        # Auto-timeout if inactive for 3 minutes
        if self.session_active and (time.time() - self.last_activity_time > self.session_timeout):
            logger.info("⏰ Session timed out due to inactivity.")
            self._end_session()
        self.hud.after(2000, self._session_monitor)

    def run(self):
        try:
            from pyside_avatar_gui import HAS_PYSIDE, PySideAvatarGUI
            if HAS_PYSIDE:
                from PySide6.QtWidgets import QApplication
                app_qt = QApplication.instance()
                if not app_qt:
                    app_qt = QApplication(sys.argv)
                qt_gui = PySideAvatarGUI()
                qt_gui.show()
                qt_gui.raise_()
                qt_gui.activateWindow()
                qt_gui.set_status("🟢 Delta Active — 2D Avatar AI GUI Live", "idle")
                logger.info("🎨 PySide6 2D Avatar AI GUI launched.")
                app_qt.exec()
                return
        except Exception as e:
            logger.debug(f"PySide6 launch fallback: {e}")

        self.hud.mainloop()

if __name__ == "__main__":
    import sys
    app = AutonomousDeltaVoiceApp()
    app.run()