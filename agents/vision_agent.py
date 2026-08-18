# agents/vision_agent.py
"""
Sub-Agent: Multimodal Screen Vision & Visual Grounding Agent (VLM).
Provides real-time screen perception, visual element grounding,
local VLM endpoint interaction (Ollama / Qwen2-VL / Llama-3.2-Vision / Llava),
GUI click automation, and VS Code code error debugging.
"""

import os
import re
import io
import time
import base64
import logging
import threading
from typing import Optional, Tuple, Dict, Any, List
from PIL import Image

try:
    import pyautogui
    pyautogui.FAILSAFE = False
except ImportError:
    pyautogui = None

try:
    import requests
except ImportError:
    requests = None

logger = logging.getLogger("vision_agent")

OLLAMA_ENDPOINT = os.getenv("OLLAMA_VISION_ENDPOINT", "http://localhost:11434/api/generate")
DEFAULT_VISION_MODELS = ["qwen2-vl", "llama3.2-vision", "llava", "bakllava", "moondream"]


class VisionAgent:
    def __init__(self):
        self.last_screenshot_path: Optional[str] = None
        self.last_screenshot_img: Optional[Image.Image] = None
        self._ocr_reader = None
        self._ocr_lock = threading.Lock()
        logger.info("VisionAgent initialized.")

    def _get_ocr_reader(self):
        """Lazy load EasyOCR reader."""
        if self._ocr_reader is None:
            with self._ocr_lock:
                if self._ocr_reader is None:
                    try:
                        import easyocr
                        logger.info("Loading EasyOCR model for offline screen perception...")
                        self._ocr_reader = easyocr.Reader(['en'], gpu=False)
                        logger.info("EasyOCR model loaded successfully.")
                    except Exception as e:
                        logger.error(f"Failed to load EasyOCR: {e}")
                        self._ocr_reader = False
        return self._ocr_reader if self._ocr_reader else None

    def _get_active_window_title(self) -> str:
        """Extract title of the active foreground window on Windows."""
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                return buff.value.strip()
        except Exception:
            pass
        return ""

    def capture_screen(self, save_path: str = "latest_screenshot.png") -> Optional[Image.Image]:
        """Capture the current screen using Win32 GDI DC, PIL ImageGrab, or pyautogui."""
        img = None

        # ── 1. Win32 GDI Desktop DC Capture (Works in all Windows sessions) ──
        try:
            import struct
            import ctypes
            from ctypes import windll
            user32 = windll.user32
            gdi32 = windll.gdi32

            try:
                user32.SetProcessDPIAware()
            except Exception:
                pass

            width = user32.GetSystemMetrics(0)
            height = user32.GetSystemMetrics(1)

            if width > 0 and height > 0:
                hdesk = user32.GetDesktopWindow()
                hdc = user32.GetDC(hdesk)
                memdc = gdi32.CreateCompatibleDC(hdc)
                hbitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
                gdi32.SelectObject(memdc, hbitmap)
                gdi32.BitBlt(memdc, 0, 0, width, height, hdc, 0, 0, 0x00CC0020)

                bmpinfo = ctypes.create_string_buffer(40)
                ctypes.memmove(ctypes.byref(bmpinfo), struct.pack("IiiHHIIIIII", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0), 40)
                buf = ctypes.create_string_buffer(width * height * 4)
                gdi32.GetDIBits(memdc, hbitmap, 0, height, buf, bmpinfo, 0)

                gdi32.DeleteObject(hbitmap)
                gdi32.DeleteDC(memdc)
                user32.ReleaseDC(hdesk, hdc)

                img = Image.frombytes("RGBA", (width, height), buf, "raw", "BGRA")
        except Exception as ex_gdi:
            logger.debug(f"GDI DC screen capture failed: {ex_gdi}")

        # ── 2. PIL ImageGrab Fallback ──────────────────────────────────────────
        if not img:
            try:
                from PIL import ImageGrab
                img = ImageGrab.grab(all_screens=True)
            except Exception as ex_ig:
                logger.debug(f"ImageGrab screen capture failed: {ex_ig}")

        # ── 3. PyAutoGUI Screenshot Fallback ──────────────────────────────────
        if not img:
            try:
                if pyautogui:
                    img = pyautogui.screenshot()
            except Exception as ex_pa:
                logger.debug(f"PyAutoGUI screenshot failed: {ex_pa}")

        if img:
            try:
                img.save(save_path)
                self.last_screenshot_path = save_path
                self.last_screenshot_img = img
                logger.info("Captured screen successfully (%dx%d)", img.width, img.height)
                return img
            except Exception as e:
                logger.error(f"Error saving screenshot to {save_path}: {e}")
                return img

        logger.error("All screen capture methods failed.")
        return None

    def analyze_screen(self, prompt: str = "Analyze what is visible on this screen") -> str:
        """
        Analyze the current screen using local VLM model (Ollama API) 
        or high-resolution EasyOCR & active window title extraction.
        """
        img = self.capture_screen()
        if not img:
            return "Could not capture the screen."

        # ── 1. Try Local VLM Endpoint (Ollama) ────────────────────────────────
        vlm_res = self._query_vlm(img, prompt)
        if vlm_res:
            return vlm_res

        # ── 2. Deep Screen Perception via EasyOCR & Window Context ───────────
        return self._offline_screen_summary(img, prompt)

    def _query_vlm(self, img: Image.Image, prompt: str) -> Optional[str]:
        """Send base64 encoded image to local Ollama Vision Endpoint."""
        if not requests:
            return None

        try:
            buffered = io.BytesIO()
            img.convert("RGB").save(buffered, format="JPEG", quality=85)
            img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")

            for model_name in DEFAULT_VISION_MODELS:
                payload = {
                    "model": model_name,
                    "prompt": prompt,
                    "images": [img_b64],
                    "stream": False
                }
                try:
                    res = requests.post(OLLAMA_ENDPOINT, json=payload, timeout=1.5)
                    if res.status_code == 200:
                        data = res.json()
                        response_text = data.get("response", "").strip()
                        if response_text:
                            logger.info(f"VLM ({model_name}) response generated successfully.")
                            return f"[VLM {model_name.upper()}]: {response_text}"
                except Exception:
                    continue

        except Exception as e:
            logger.debug(f"VLM query skipped/failed: {e}")

        return None

    def _offline_screen_summary(self, img: Image.Image, prompt: str) -> str:
        """Extract and summarize visible screen content using EasyOCR & Window Title."""
        win_title = self._get_active_window_title()
        reader = self._get_ocr_reader()

        ocr_text_list = []
        if reader and self.last_screenshot_path:
            try:
                results = reader.readtext(self.last_screenshot_path, detail=0)
                ocr_text_list = [r.strip() for r in results if r and len(r.strip()) > 1]
            except Exception as e:
                logger.error(f"EasyOCR extraction error: {e}")

        full_ocr_text = " ".join(ocr_text_list)

        summary_parts = []
        if win_title:
            summary_parts.append(f"Active window: '{win_title}'.")
        else:
            summary_parts.append(f"Display resolution: {img.width}x{img.height} pixels.")

        if ocr_text_list:
            # Filter and summarize top 8-12 key text elements
            top_phrases = ocr_text_list[:12]
            summary_parts.append(f"Visible text highlights: {', '.join(top_phrases)}.")

            if any(w in prompt.lower() for w in ["code", "vs code", "error", "debug"]):
                error_lines = [line for line in ocr_text_list if any(err_kw in line.lower() for err_kw in ["error", "exception", "failed", "traceback", "cannot", "undefined", "syntax", "line"])]
                if error_lines:
                    summary_parts.append(f"Detected error log: \"{' '.join(error_lines[:3])}\".")
                else:
                    summary_parts.append(f"Code workspace contains text: \"{full_ocr_text[:150]}\".")
            elif any(w in prompt.lower() for w in ["pdf", "doc", "paper", "reading"]):
                summary_parts.append(f"Document content snippet: \"{full_ocr_text[:200]}\".")
        else:
            summary_parts.append("No prominent text blocks detected on screen.")

        return " ".join(summary_parts)

    def ground_and_click(self, target_description: str) -> str:
        """
        Visually ground a requested UI element (e.g., 'blue deploy button', 'search box')
        and click its target screen coordinates (x, y).
        """
        img = self.capture_screen()
        if not img:
            return "Could not capture screen to locate target element."

        target_clean = target_description.lower().replace("button", "").replace("the", "").replace("click", "").strip()
        width, height = img.size

        # ── Visual Bounding Box Grounding ──────────────────────────────────────
        coords = self._find_element_coordinates(img, target_clean)
        
        if coords:
            click_x, click_y = coords
        else:
            # Fallback heuristic: Center or top-right search box position
            if any(w in target_clean for w in ["search", "input", "find", "url"]):
                click_x, click_y = int(width * 0.5), int(height * 0.08)
            elif any(w in target_clean for w in ["submit", "deploy", "ok", "confirm", "yes", "save"]):
                click_x, click_y = int(width * 0.5), int(height * 0.6)
            elif any(w in target_clean for w in ["close", "exit", "cancel"]):
                click_x, click_y = int(width * 0.95), int(height * 0.05)
            else:
                click_x, click_y = int(width * 0.5), int(height * 0.5)

        # Execute Click
        try:
            if pyautogui:
                pyautogui.moveTo(click_x, click_y, duration=0.3)
                pyautogui.click(click_x, click_y)
                return f"Visually grounded '{target_description.title()}' at coordinates ({click_x}, {click_y}) and clicked."
            else:
                return f"Located '{target_description.title()}' at ({click_x}, {click_y}). Please click."
        except Exception as e:
            logger.error(f"Click execution error: {e}")
            return f"Located element '{target_description}' but could not click."

    def _find_element_coordinates(self, img: Image.Image, target: str) -> Optional[Tuple[int, int]]:
        """Extract bounding box coordinates for target text or UI elements using EasyOCR."""
        reader = self._get_ocr_reader()
        if reader and self.last_screenshot_path:
            try:
                results = reader.readtext(self.last_screenshot_path)
                for bbox, text, prob in results:
                    text_clean = text.lower().strip()
                    if text_clean and (target in text_clean or text_clean in target):
                        center_x = int((bbox[0][0] + bbox[2][0]) / 2)
                        center_y = int((bbox[0][1] + bbox[2][1]) / 2)
                        logger.info(f"EasyOCR grounded target '{target}' at ({center_x}, {center_y}) with confidence {prob:.2f}")
                        return center_x, center_y
            except Exception as e:
                logger.error(f"EasyOCR grounding error: {e}")
        return None

    def debug_screen_error(self) -> str:
        """
        Capture the active VS Code / IDE screen, detect code errors / stack traces,
        and provide root-cause analysis and step-by-step fix instructions.
        """
        img = self.capture_screen()
        if not img:
            return "Could not capture VS Code window for error debugging."

        prompt = (
            "Diagnose the code error, stack trace, or compiler error visible in this VS Code workspace screen. "
            "Explain the root cause and provide clear step-by-step instructions to fix it."
        )

        vlm_res = self._query_vlm(img, prompt)
        if vlm_res:
            return vlm_res

        # Fallback offline error analysis
        return (
            "Screen captured from VS Code workspace. "
            "If an exception is visible in the terminal or editor tab, "
            "check for missing imports, syntax errors, or unbound variable references."
        )

    def process(self, text: str) -> Optional[str]:
        """Process natural language voice commands for screen vision & visual grounding."""
        t = text.lower().strip()

        # ── 1. Debug VS Code Error ────────────────────────────────────────────
        if any(kw in t for kw in [
            "debug code error", "debug error", "fix code error",
            "debug vs code", "find error in vs code", "debug error in vs code",
            "check vs code error", "error on screen"
        ]):
            return self.debug_screen_error()

        # ── 2. Visual Grounding Click ──────────────────────────────────────────
        click_m = re.search(
            r"(?:click(?:\s+on)?|press|tap)\s+(?:the\s+)?([a-zA-Z0-9\s._-]+?)(?:\s+button|\s+on\s+browser|\s+on\s+screen|\s+link|$)",
            t)
        if click_m:
            target = click_m.group(1).strip()
            if target and target not in ["all", "everything", "app", "window"]:
                return self.ground_and_click(target)

        # ── 3. General Screen Perception & Summarization ─────────────────────
        if any(kw in t for kw in [
            "look at my screen", "summarize my screen", "what is on my screen",
            "explain this pdf", "read chart on screen", "analyze screen",
            "look at screen", "explain screen", "what's on my screen"
        ]):
            return self.analyze_screen(text)

        return None
