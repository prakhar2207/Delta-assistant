# speaker_verification.py
"""
Lightweight Open-Source Voice Biometrics & Speaker Verification Module.
Computes 16-dimensional MFCC & Spectral Formant feature signatures
using pure Python/NumPy to verify unique speaker identity locally.
"""
import os
import json
import time
import numpy as np
import logging
from typing import Optional, Tuple, List

logger = logging.getLogger("speaker_verification")

VOICEPRINT_FILE = "user_voiceprint.json"


def _dct_type2(x: np.ndarray, num_ceps: int = 13) -> np.ndarray:
    """Compute Type-II Discrete Cosine Transform (DCT) to get MFCCs."""
    N = x.shape[-1]
    n = np.arange(N)
    k = np.arange(num_ceps)[:, None]
    dct_matrix = np.cos(np.pi * k * (2 * n + 1) / (2.0 * N))
    return np.dot(dct_matrix, x)


class SpeakerVerifier:
    def __init__(self, voiceprint_path: str = VOICEPRINT_FILE):
        self.voiceprint_path = voiceprint_path
        self.reference_embedding: Optional[np.ndarray] = None
        self.similarity_threshold: float = 0.72  # Cosine similarity threshold (0 to 1)
        self.load_voiceprint()

    def extract_features(self, audio_data: bytes, sample_rate: int = 16000) -> Optional[np.ndarray]:
        """
        Extract 16-dimensional acoustic MFCC & Spectral Formant features from 16kHz PCM audio.
        Differentiates speaker voice timbre, pitch (F0), and vocal tract formants.
        """
        try:
            if not audio_data or len(audio_data) < 3200:
                return None

            samples = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

            # Energy threshold filter to avoid background silence
            energy = float(np.mean(samples ** 2))
            if energy < 0.0005:
                return None

            # Frame setup
            frame_len = int(sample_rate * 0.025)  # 25ms
            hop_len = int(sample_rate * 0.010)    # 10ms
            num_frames = (len(samples) - frame_len) // hop_len

            if num_frames < 5:
                return None

            window = np.hanning(frame_len)
            n_fft = 512
            n_filters = 26

            # Build Mel Filterbank
            low_freq_mel = 0
            high_freq_mel = (2595 * np.log10(1 + (sample_rate / 2) / 700))
            mel_points = np.linspace(low_freq_mel, high_freq_mel, n_filters + 2)
            hz_points = (700 * (10**(mel_points / 2595) - 1))
            bin_points = np.floor((n_fft + 1) * hz_points / sample_rate).astype(int)

            fbank = np.zeros((n_filters, int(n_fft / 2 + 1)))
            for m in range(1, n_filters + 1):
                f_m_minus = bin_points[m - 1]
                f_m = bin_points[m]
                f_m_plus = bin_points[m + 1]

                for k in range(f_m_minus, f_m):
                    fbank[m - 1, k] = (k - bin_points[m - 1]) / (bin_points[m] - bin_points[m - 1] + 1e-6)
                for k in range(f_m, f_m_plus):
                    fbank[m - 1, k] = (bin_points[m + 1] - k) / (bin_points[m + 1] - bin_points[m] + 1e-6)

            frame_mfccs = []
            for i in range(min(num_frames, 120)):
                start = i * hop_len
                frame = samples[start : start + frame_len] * window
                fft_mag = np.abs(np.fft.rfft(frame, n=n_fft))
                
                # Mel energies
                filter_banks = np.dot(fbank, fft_mag)
                filter_banks = np.where(filter_banks == 0, np.finfo(float).eps, filter_banks)
                log_fbank = np.log(filter_banks)

                # 13 MFCCs via DCT
                mfcc = _dct_type2(log_fbank, num_ceps=13)

                # Spectral centroid (formant frequency distribution indicator)
                freqs = np.fft.rfftfreq(n_fft, d=1.0/sample_rate)
                spectral_centroid = float(np.sum(freqs * fft_mag) / (np.sum(fft_mag) + 1e-6))
                spectral_spread = float(np.sqrt(np.sum(((freqs - spectral_centroid)**2) * fft_mag) / (np.sum(fft_mag) + 1e-6)))
                
                # Combine into 16-dim feature vector
                feat = np.append(mfcc, [spectral_centroid / 4000.0, spectral_spread / 4000.0, energy * 100.0])
                frame_mfccs.append(feat)

            frame_mfccs = np.array(frame_mfccs)
            mean_vector = np.mean(frame_mfccs, axis=0)

            norm = np.linalg.norm(mean_vector)
            if norm > 0:
                mean_vector /= norm

            return mean_vector

        except Exception as e:
            logger.error(f"Error extracting voice features: {e}")
            return None

    def verify_speaker(self, audio_data: bytes, sample_rate: int = 16000) -> Tuple[bool, float]:
        """
        Verify if audio matches the enrolled user's voice signature.
        Returns (is_verified: bool, similarity_score: float).
        If un-enrolled, defaults to True until voice calibration is run.
        """
        if self.reference_embedding is None:
            return True, 1.0

        current_vector = self.extract_features(audio_data, sample_rate)
        if current_vector is None:
            return False, 0.0

        cosine_sim = float(np.dot(self.reference_embedding, current_vector))
        is_match = cosine_sim >= self.similarity_threshold

        logger.info(f"Speaker verification score: {cosine_sim:.3f} (Threshold: {self.similarity_threshold}) -> Match: {is_match}")
        return is_match, cosine_sim

    def record_and_enroll(self, duration: float = 4.0, sample_rate: int = 16000) -> bool:
        """
        Record microphone audio live for `duration` seconds and save the enrolled voiceprint.
        """
        try:
            import sounddevice as sd
            logger.info(f"[Biometrics] Recording calibration audio for {duration} seconds...")
            audio_data = sd.rec(int(duration * sample_rate), samplerate=sample_rate, channels=1, dtype='int16')
            sd.wait()
            raw_bytes = audio_data.tobytes()

            vec = self.extract_features(raw_bytes, sample_rate)
            if vec is not None:
                self.reference_embedding = vec
                self.save_voiceprint()
                logger.info("[Biometrics] User voice signature enrolled successfully!")
                return True
            else:
                logger.error("[Biometrics] Could not extract clear features from calibration recording.")
                return False
        except Exception as e:
            logger.error(f"Error recording voice calibration: {e}")
            return False

    def save_voiceprint(self):
        """Save vector to local JSON file."""
        if self.reference_embedding is not None:
            data = {
                "voiceprint": self.reference_embedding.tolist(),
                "threshold": self.similarity_threshold,
                "enrolled_at": str(time.strftime("%Y-%m-%d %H:%M:%S"))
            }
            with open(self.voiceprint_path, "w") as f:
                json.dump(data, f, indent=2)

    def load_voiceprint(self) -> bool:
        """Load enrolled voiceprint from local JSON file if exists."""
        if os.path.exists(self.voiceprint_path):
            try:
                with open(self.voiceprint_path, "r") as f:
                    data = json.load(f)
                    self.reference_embedding = np.array(data["voiceprint"], dtype=np.float32)
                    self.similarity_threshold = data.get("threshold", 0.72)
                    logger.info("Enrolled user voiceprint loaded.")
                    return True
            except Exception as e:
                logger.error(f"Error loading voiceprint: {e}")
        return False

    def is_enrolled(self) -> bool:
        return self.reference_embedding is not None
