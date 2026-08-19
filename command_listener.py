import speech_recognition as sr
import time
from typing import Optional, Tuple
import logging
import re

from speaker_verification import SpeakerVerifier

class ImprovedListener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        
        # Optimized speech recognition thresholds for clear voice capture
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.15
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.2
        self.recognizer.non_speaking_duration = 0.4
        
        self.logger = logging.getLogger("ImprovedListener")
        self.microphone_initialized = False
        
        # Speaker verification engine
        self.verifier = SpeakerVerifier()
        
        # Initialize microphone instance
        self._init_microphone()

    def _init_microphone(self):
        """Initialize microphone once with fallback to sounddevice if PyAudio is missing"""
        try:
            self.microphone = sr.Microphone()
            self.microphone_initialized = True
            self.logger.info("Microphone instance ready.")
        except Exception as e:
            self.logger.warning(f"PyAudio Microphone unavailable: {e}. sounddevice recorder active.")
            self.microphone = None
            self.microphone_initialized = True

    def _adjust_for_ambient_noise(self):
        """Adjust recognizer for ambient noise with robust energy threshold floor"""
        if self.microphone:
            try:
                with self.microphone as source:
                    self.logger.info("Adjusting for ambient noise...")
                    self.recognizer.adjust_for_ambient_noise(source, duration=1.0)
                    if self.recognizer.energy_threshold < 200:
                        self.recognizer.energy_threshold = 350
                    self.logger.info(f"Energy threshold set to: {self.recognizer.energy_threshold}")
            except Exception as e:
                self.logger.error(f"Error adjusting for ambient noise: {e}")

    def _is_valid_command(self, text: str, confidence: float = 0.0) -> bool:
        """Validate if the recognized speech is a meaningful command"""
        if not text or len(text.strip()) == 0:
            return False
            
        if confidence > 0 and confidence < 0.5:
            return False
            
        text_lower = text.lower().strip()
        meaningless_phrases = ["the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by"]
        words = text_lower.split()
        meaningful_words = [w for w in words if w not in meaningless_phrases and len(w) > 2]
        
        return len(meaningful_words) >= 1 or len(words) >= 2

    def _clean_transcript(self, text: str) -> str:
        """Clean and normalize transcript with phonetic misrecognition corrections."""
        if not text:
            return ""
            
        cleaned = ' '.join(text.strip().split())
        corrections = {
            "entry cavity": "antigravity",
            "anti gravity": "antigravity",
            "close antiquity": "close delta",
            "mac app": "app",
            "widow": "window",
            "whats app": "whatsapp",
            "what's app": "whatsapp",
            "whats app web": "whatsapp web",
            "what's app web": "whatsapp web",
            "one drive": "onedrive",
            "one drive web": "onedrive web",
            "one drive on browser": "onedrive on browser",
            "ms word": "ms word",
            "open world": "open word",
            "open work": "open word",
            "prakash sing": "prakash singh",
            "gaming hub": "gaming hub",
        }
        
        for wrong, correct in corrections.items():
            if wrong in cleaned.lower():
                cleaned = re.sub(re.escape(wrong), correct, cleaned, flags=re.IGNORECASE)
                
        return cleaned

    def listen_for_command(self, timeout: int = 10, phrase_time_limit: int = 8) -> Tuple[Optional[str], float]:
        """Listen for a voice command continuously and verify speaker biometrics."""
        if not self.microphone_initialized:
            self.logger.error("Microphone not initialized")
            return None, 0.0
            
        try:
            self.logger.info("Listening for command...")
            
            # FR-2.2 Barge-in check: If AI is speaking and user starts talking, halt audio instantly
            try:
                from minimal_tts import minimal_tts
                if minimal_tts.is_speaking:
                    minimal_tts.stop()
            except Exception:
                pass
            
            if self.microphone:
                with self.microphone as source:
                    try:
                        audio = self.recognizer.listen(
                            source, 
                            timeout=timeout, 
                            phrase_time_limit=phrase_time_limit
                        )
                    except sr.WaitTimeoutError:
                        self.logger.info("Listening timeout - no speech detected")
                        return None, 0.0
            else:
                import sounddevice as sd
                sample_rate = 16000
                duration = 4
                audio_data = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='int16')
                sd.wait()
                raw_pcm = audio_data.tobytes()
                audio = sr.AudioData(raw_pcm, sample_rate, 2)

            self.logger.info("Processing audio...")

            # ── 1. Voice Biometrics Speaker Verification ─────────────────────
            if self.verifier.is_enrolled():
                raw_pcm = audio.get_raw_data(convert_rate=16000, convert_width=2)
                is_match, score = self.verifier.verify_speaker(raw_pcm, sample_rate=16000)
                if not is_match:
                    self.logger.warning(
                        f"❌ [Biometrics] VOICE MISMATCH DETECTED (Score: {score:.3f} < {self.verifier.similarity_threshold}). Command blocked!"
                    )
                    return "UNAUTHORIZED_SPEAKER", 0.0
            
            # ── 2. Speech Recognition ─────────────────────────────────────────
            transcript, confidence = self._recognize_speech(audio)
            
            if transcript and self._is_valid_command(transcript, confidence):
                cleaned_transcript = self._clean_transcript(transcript)
                self.logger.info(f"Valid command recognized: '{cleaned_transcript}' (confidence: {confidence:.2f})")
                return cleaned_transcript, confidence
            else:
                self.logger.info(f"Invalid or low-confidence command: '{transcript}' (confidence: {confidence:.2f})")
                return None, confidence
                
        except Exception as e:
            self.logger.error(f"Error in listen_for_command: {e}")
            return None, 0.0

    def _recognize_speech(self, audio) -> Tuple[Optional[str], float]:
        """Try multiple speech recognition approaches"""
        try:
            # Primary recognition with Google
            transcript = self.recognizer.recognize_google(audio)
            confidence = 0.7  # Google doesn't return confidence, so we estimate
            
            self.logger.info(f"Google recognition: '{transcript}'")
            return transcript, confidence
            
        except sr.UnknownValueError:
            self.logger.info("Google Speech Recognition could not understand audio")
            return None, 0.0
            
        except sr.RequestError as e:
            self.logger.error(f"Could not request results from Google Speech Recognition service; {e}")
            # Fallback to other recognizers if available
            return self._fallback_recognize(audio)

    def _fallback_recognize(self, audio) -> Tuple[Optional[str], float]:
        """Fallback recognition methods"""
        try:
            # Try Sphinx if installed (offline)
            try:
                transcript = self.recognizer.recognize_sphinx(audio)
                self.logger.info(f"Sphinx recognition: '{transcript}'")
                return transcript, 0.5  # Lower confidence for Sphinx
            except:
                pass
                
        except Exception as e:
            self.logger.error(f"Fallback recognition failed: {e}")
            
        return None, 0.0

    def cleanup(self):
        """Clean up resources"""
        self.microphone_initialized = False

# Usage example and test function
def test_listener():
    """Test the improved listener"""
    listener = ImprovedListener()
    
    print("ImprovedListener test - Speak a command after the beep...")
    print("Listening for 10 seconds...")
    
    transcript, confidence = listener.listen_for_command(timeout=10)
    
    if transcript:
        print(f"✅ Success! Command: '{transcript}' (confidence: {confidence:.2f})")
        return transcript
    else:
        print("❌ No valid command detected")
        return None

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    test_listener()