import speech_recognition as sr
import time
from typing import Optional, Tuple
import logging

class ImprovedListener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        
        # Optimized settings for better recognition
        self.recognizer.energy_threshold = 400  # Increased to filter background noise
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.15
        self.recognizer.pause_threshold = 1.0  # Increased pause threshold
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.5
        
        self.logger = logging.getLogger("ImprovedListener")
        self.microphone_initialized = False
        
        # Initialize microphone only once
        self._init_microphone()

    def _init_microphone(self):
        """Initialize microphone once"""
        try:
            self.microphone = sr.Microphone()
            # Adjust for ambient noise during initialization
            self._adjust_for_ambient_noise()
            self.microphone_initialized = True
            self.logger.info("Microphone initialized successfully")
        except Exception as e:
            self.logger.error(f"Error initializing microphone: {e}")
            self.microphone_initialized = False

    def _adjust_for_ambient_noise(self):
        """Adjust recognizer for ambient noise with better settings"""
        try:
            with self.microphone as source:
                self.logger.info("Adjusting for ambient noise... (2 seconds)")
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
                self.logger.info(f"Energy threshold set to: {self.recognizer.energy_threshold}")
        except Exception as e:
            self.logger.error(f"Error adjusting for ambient noise: {e}")

    def _is_valid_command(self, text: str, confidence: float = 0.0) -> bool:
        """Validate if the recognized speech is a meaningful command"""
        if not text or len(text.strip()) == 0:
            return False
            
        # Filter out low-confidence results
        if confidence > 0 and confidence < 0.6:  # Increased minimum confidence
            return False
            
        text_lower = text.lower().strip()
        
        # Filter out meaningless partial phrases
        meaningless_phrases = [
            "the", "a", "an", "and", "or", "but", "in", "on", "at", 
            "to", "for", "of", "with", "by", "he", "she", "it", "they"
        ]
        
        words = text_lower.split()
        meaningful_words = [w for w in words if w not in meaningless_phrases and len(w) > 2]
        
        # Require at least 2 meaningful words or one meaningful word with context
        if len(meaningful_words) >= 2:
            return True
        elif len(meaningful_words) == 1 and len(words) >= 2:
            # Single meaningful word but in a phrase context
            return True
            
        return False

    def _clean_transcript(self, text: str) -> str:
        """Clean and normalize the transcript"""
        if not text:
            return ""
            
        # Remove extra whitespace and normalize
        cleaned = ' '.join(text.strip().split())
        
        # Basic grammar corrections for common misrecognitions
        corrections = {
            "widow": "window",
            "hey delta": "delta",
            "build up": "built up",
            "looked on": "look on",
            "look nice": "look nice"
        }
        
        for wrong, correct in corrections.items():
            if wrong in cleaned.lower():
                cleaned = cleaned.replace(wrong, correct)
                
        return cleaned

    def listen_for_command(self, timeout: int = 10, phrase_time_limit: int = 8) -> Tuple[Optional[str], float]:
        """
        Listen for a voice command with improved recognition
        
        Returns:
            Tuple of (transcript, confidence) or (None, 0.0) if no valid command
        """
        if not self.microphone_initialized:
            self.logger.error("Microphone not initialized")
            return None, 0.0
            
        try:
            self.logger.info("Listening for command...")
            
            # Use microphone as context manager for each listening session
            with self.microphone as source:
                # Re-adjust for ambient noise periodically
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                try:
                    audio = self.recognizer.listen(
                        source, 
                        timeout=timeout, 
                        phrase_time_limit=phrase_time_limit
                    )
                except sr.WaitTimeoutError:
                    self.logger.info("Listening timeout - no speech detected")
                    return None, 0.0

            self.logger.info("Processing audio...")
            
            # Try multiple recognition strategies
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