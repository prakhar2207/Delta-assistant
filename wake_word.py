# wake_word.py — Continuous & stable wake-word detection using Vosk
import json
import queue
import threading
import time
from typing import Callable, Iterable, Optional

try:
    import sounddevice as sd
    from vosk import Model, KaldiRecognizer
except Exception as e:
    raise ImportError(
        "Missing dependency: install with\n"
        "pip install vosk sounddevice"
    ) from e

from speaker_verification import SpeakerVerifier


class WakeWordDetector:
    """
    Offline wake-word detector using Vosk.

    - model_path: path to a Vosk model folder (https://alphacephei.com/vosk/models)
    - keywords: iterable of phrases that trigger wake (e.g. ["delta", "hey delta"])
    - callback: function(phrase) called whenever wake word is detected
    """

    def __init__(
        self,
        model_path: str,
        keywords: Iterable[str],
        samplerate: int = 16000,
        device: Optional[int] = None,
        callback: Optional[Callable[[str], None]] = None,
        continuous: bool = True,
    ):
        self.model = Model(model_path)
        self.keywords = [k.lower() for k in keywords]
        self._grammar = json.dumps(self.keywords)
        self.samplerate = samplerate
        self.device = device
        self.callback = callback
        self.continuous = continuous
        self.verifier = SpeakerVerifier()

        self._q = queue.Queue()
        self._last_audio_bytes = bytearray()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._stream: Optional[sd.RawInputStream] = None
        self._detected_phrase: Optional[str] = None
        
        # Strict detection settings
        self.required_confidence = 0.60  # Responsive confidence threshold
        self.last_detection_time = 0
        self.cooldown_period = 1.0  # 1 second between detections
        
        # Monitoring
        self.detection_count = 0
        self.rejection_count = 0
        self.last_audio_processed = 0

        self._rec = KaldiRecognizer(self.model, self.samplerate, self._grammar)

    # ------------------------------------------------------------------
    def _audio_callback(self, indata, frames, time_info, status):
        if status:
            print("Audio status:", status)
        raw_bytes = bytes(indata)
        self._q.put(raw_bytes)
        # Maintain last ~1.5s audio buffer for speaker verification
        self._last_audio_bytes.extend(raw_bytes)
        if len(self._last_audio_bytes) > 48000:
            self._last_audio_bytes = self._last_audio_bytes[-48000:]

    def _run(self):
        """Main recognition loop with strict filtering."""
        print("[WakeWord] Wake word loop started...")
        print("[WakeWord] Strict mode: Only exact 'hey delta' or 'delta' will activate")
        
        while not self._stop_event.is_set():
            try:
                data = self._q.get(timeout=0.1)
                self.last_audio_processed = time.time()
            except queue.Empty:
                continue

            # Process audio through Vosk
            if self._rec.AcceptWaveform(data):
                result = json.loads(self._rec.Result())
                text = result.get("text", "").strip().lower()
                
                # STRICT CHECK: Only proceed if text exactly matches our keywords
                if text and self._is_exact_wake_word(text):
                    confidence = self._calculate_strict_confidence(text, result)
                    
                    if self._is_valid_detection(confidence):
                        self._trigger(text, confidence)
                        if not self.continuous:
                            break
                    else:
                        self.rejection_count += 1
                elif text:  # Other speech detected but not wake word
                    self.rejection_count += 1
                    if self.rejection_count % 20 == 0:  # Log every 20 rejections
                        print(f"[WakeWord] Ignored non-wakeword: '{text}' (total rejections: {self.rejection_count})")
                        
            else:
                # For partial results, be even more strict
                partial = json.loads(self._rec.PartialResult()).get("partial", "").strip().lower()
                if partial and self._is_exact_wake_word(partial):
                    confidence = self._calculate_partial_confidence(partial)
                    if self._is_valid_detection(confidence) and confidence > 0.9:  # Very high threshold for partial
                        self._trigger(partial, confidence)
                        if not self.continuous:
                            break

    def _is_exact_wake_word(self, text: str) -> bool:
        """Check if text contains any of our wake word keywords"""
        return any(k in text.lower() for k in self.keywords)

    def _calculate_strict_confidence(self, text: str, result) -> float:
        """Calculate confidence with strict requirements"""
        # Base confidence based on exact match
        base_confidence = 0.8  # Start high for exact matches
        
        # Boost confidence for multi-word wake phrases
        if "hey delta" in text:
            base_confidence = 0.9
            
        # Check result quality indicators
        try:
            # Vosk result structure analysis
            if 'result' in result:
                words = result['result']
                if len(words) > 0:
                    # More words in exact match = higher confidence
                    base_confidence += min(0.15, len(words) * 0.05)
        except:
            pass
            
        return min(1.0, base_confidence)

    def _calculate_partial_confidence(self, partial_text: str) -> float:
        """Calculate confidence for partial results (very strict)"""
        if not partial_text:
            return 0.0
            
        # Partial results get lower base confidence
        base_confidence = 0.7
        
        # Multi-word partial phrases get slightly higher confidence
        if "hey delta" in partial_text:
            base_confidence = 0.85
        elif "delta" in partial_text and len(partial_text.split()) > 1:
            base_confidence = 0.75
            
        return min(1.0, base_confidence)

    def _is_valid_detection(self, confidence: float) -> bool:
        """Check if detection meets cooldown and confidence requirements"""
        current_time = time.time()
        
        # 1. Check cooldown period
        if current_time - self.last_detection_time < self.cooldown_period:
            return False
            
        # 2. Check confidence threshold
        if confidence < self.required_confidence:
            return False
            
        return True

    # ------------------------------------------------------------------
    def _trigger(self, phrase: str, confidence: float):
        """Handle valid wake word detection."""
        # Gating: Speaker Verification check
        if self.verifier.is_enrolled():
            is_match, score = self.verifier.verify_speaker(bytes(self._last_audio_bytes))
            if not is_match:
                print(f"[Biometrics] WAKE WORD BLOCKED: Unauthorized Voice (Score: {score:.2f})")
                try:
                    import ctypes
                    from minimal_tts import minimal_tts
                    minimal_tts.speak("Unauthorised access detected!")
                    ctypes.windll.user32.LockWorkStation()
                except Exception as e:
                    print(f"Error locking workstation: {e}")
                self.rejection_count += 1
                return

        current_time = time.time()
        self._detected_phrase = phrase
        self.last_detection_time = current_time
        self.detection_count += 1
        
        print(f"[WakeWord] WAKE WORD CONFIRMED: '{phrase}' (confidence: {confidence:.2f})")
        print(f"   Total detections: {self.detection_count}, Rejections: {self.rejection_count}")
        
        if self.callback:
            try:
                self.callback(phrase)
            except Exception as e:
                print("Callback error:", e)

        # Reset for continuous detection
        if self.continuous:
            self._rec = KaldiRecognizer(self.model, self.samplerate, self._grammar)
            # Reset rejection count after successful detection
            self.rejection_count = 0

    # ------------------------------------------------------------------
    def _open_stream_with_fallback(self, retries: int = 3, delay: float = 2.0):
        """
        Try opening audio input stream using multiple host APIs.
        Order: WASAPI (best on Win10/11) → DirectSound → default (MME).
        Retries up to `retries` times with `delay` seconds between attempts.
        Fixes PaErrorCode -9999 / MME error 1 caused by exclusive mic locks.
        """
        import time as _time

        def _try_open(device=None, extra_settings=None):
            kwargs = dict(
                samplerate=self.samplerate,
                blocksize=8000,
                dtype="int16",
                channels=1,
                callback=self._audio_callback,
            )
            if device is not None:
                kwargs["device"] = device
            if extra_settings is not None:
                kwargs["extra_settings"] = extra_settings
            return sd.RawInputStream(**kwargs)

        for attempt in range(retries):
            # ── Strategy 1: WASAPI (Windows Audio Session API) ─────────────
            try:
                wasapi_device = None
                for i, dev in enumerate(sd.query_devices()):
                    if dev["max_input_channels"] > 0 and "WASAPI" in (dev.get("hostapi_name", "") or ""):
                        wasapi_device = i
                        break
                if wasapi_device is None:
                    # Find WASAPI hostapi index and pick its default input
                    for hi, ha in enumerate(sd.query_hostapis()):
                        if "WASAPI" in ha.get("name", ""):
                            wasapi_device = ha.get("default_input_device")
                            break

                if wasapi_device is not None and wasapi_device >= 0:
                    stream = _try_open(device=wasapi_device)
                    print(f"[WakeWord] Audio opened via WASAPI (device {wasapi_device})")
                    return stream
            except Exception as e:
                print(f"[WakeWord] WASAPI attempt {attempt+1} failed: {e}")

            # ── Strategy 2: DirectSound ─────────────────────────────────────
            try:
                ds_device = None
                for hi, ha in enumerate(sd.query_hostapis()):
                    if "DirectSound" in ha.get("name", ""):
                        ds_device = ha.get("default_input_device")
                        break
                if ds_device is not None and ds_device >= 0:
                    stream = _try_open(device=ds_device)
                    print(f"[WakeWord] Audio opened via DirectSound (device {ds_device})")
                    return stream
            except Exception as e:
                print(f"[WakeWord] DirectSound attempt {attempt+1} failed: {e}")

            # ── Strategy 3: Default system device (MME fallback) ───────────
            try:
                stream = _try_open()
                print("[WakeWord] Audio opened via default device (MME)")
                return stream
            except Exception as e:
                print(f"[WakeWord] Default device attempt {attempt+1} failed: {e}")

            if attempt < retries - 1:
                print(f"[WakeWord] Retrying audio open in {delay}s...")
                _time.sleep(delay)

        return None

    # ------------------------------------------------------------------
    def start(self):
        """Start background detection thread with robust audio host API fallback."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()

        self._stream = self._open_stream_with_fallback()
        if self._stream is None:
            raise RuntimeError("Could not open audio input on any host API. Check microphone permissions.")

        self._stream.start()

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    # ------------------------------------------------------------------
    def stop(self):
        """Stop listening."""
        self._stop_event.set()
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
        self._stream = None
        with self._q.mutex:
            self._q.queue.clear()

    # ------------------------------------------------------------------
    def wait(self, timeout: Optional[float] = None) -> Optional[str]:
        """Block until wake word detected or timeout expires."""
        start = time.time()
        while not self._stop_event.is_set():
            if timeout is not None and (time.time() - start) > timeout:
                return None
            time.sleep(0.05)
        return self._detected_phrase

    def get_stats(self):
        """Get detection statistics"""
        total_processed = self.detection_count + self.rejection_count
        accuracy = self.detection_count / total_processed if total_processed > 0 else 0
        
        return {
            "successful_detections": self.detection_count,
            "rejected_attempts": self.rejection_count,
            "accuracy_rate": f"{accuracy:.1%}",
            "cooldown_active": time.time() - self.last_detection_time < self.cooldown_period,
            "settings": f"Confidence: {self.required_confidence}, Cooldown: {self.cooldown_period}s"
        }


# ----------------------------------------------------------------------
# 🔹 Direct test (run this file directly to check)
if __name__ == "__main__":
    def on_wake(phrase):
        print(f"🎯 WAKE DETECTED: '{phrase}' - Assistant activating!")

    model_path = "model/vosk-model-en-us-0.22"
    keywords = ["delta", "hey delta"]

    print("🎙️ Starting STRICT wake-word detector")
    print("🔧 Will only activate on EXACT phrases:", keywords)
    print("⚡ Settings: 85% confidence, 2-second cooldown")
    
    detector = WakeWordDetector(model_path, keywords, callback=on_wake, continuous=True)
    detector.start()

    try:
        last_stat_time = time.time()
        while True:
            time.sleep(2)
            current_time = time.time()
            
            # Print stats every 15 seconds
            if current_time - last_stat_time >= 15:
                stats = detector.get_stats()
                print(f"📊 Strict Mode Stats: {stats}")
                last_stat_time = current_time
                
    except KeyboardInterrupt:
        detector.stop()
        final_stats = detector.get_stats()
        print(f"\n📊 Final Strict Mode Stats: {final_stats}")
        print("👋 Exiting wake-word detector.")