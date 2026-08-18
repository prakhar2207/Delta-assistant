# agents/nlu_engine.py
"""
Smart NLU (Natural Language Understanding) Intent Engine for Delta AI Assistant.

Uses TF-IDF + cosine similarity for ultra-fast (<5ms) intent classification
and regex-based slot extraction. Zero GPU, zero cloud, zero heavy dependencies.

Understands complex, natural language commands like:
  - "close all apps except chrome"
  - "send a message to John on whatsapp saying I'll be late"
  - "delete temp files older than a week"
  - "what's the largest file in my downloads folder"
"""
import re
import math
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any

logger = logging.getLogger("nlu_engine")


@dataclass
class Intent:
    name: str
    confidence: float
    slots: Dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""

    def has_slot(self, key: str) -> bool:
        return key in self.slots and self.slots[key]


# ─── Intent Training Corpus ───────────────────────────────────────────────────
# Each entry: (intent_name, [example phrases])
INTENT_CORPUS = [
    # === SYSTEM CONTROL ===
    ("CLOSE_APP", [
        "close chrome", "close notepad", "kill notepad", "terminate chrome",
        "stop whatsapp", "exit discord", "shut down spotify", "close the browser",
        "close this window", "close that app",
    ]),
    ("CLOSE_ALL_EXCEPT", [
        "close all apps except chrome", "close everything except spotify",
        "close all applications other than discord", "shut everything down except notepad",
        "kill all processes except chrome", "close all except whatsapp",
        "close everything other than chrome", "terminate all apps but discord",
        "close all running apps other than", "close all but chrome",
        "turn off everything except", "shut all apps except",
    ]),
    ("OPEN_APP", [
        "open chrome", "launch notepad", "start spotify", "open calculator",
        "open file explorer", "launch discord", "start whatsapp", "open settings",
        "run notepad", "open the browser", "open onedrive", "open ms word",
        "open word", "open excel", "open powerpoint", "open gaming hub",
        "open indian gaming hub", "open women gaming hub", "open netflix app",
        "open folder", "open downloads folder", "open documents", "open whatsapp app",
        "open mac app", "open code", "open terminal",
    ]),
    ("LOCK_SCREEN", [
        "lock screen", "lock the screen", "lock pc", "lock laptop",
        "lock my computer", "lock workstation",
    ]),
    ("SIGN_OUT", [
        "sign out", "log out", "log off", "sign me out", "logout of windows",
    ]),
    ("SHUTDOWN_PC", [
        "shut down pc", "shutdown computer", "turn off computer", "power off",
        "shut down windows",
    ]),
    ("RESTART_PC", [
        "restart pc", "restart computer", "reboot windows", "reboot my pc",
    ]),
    ("CALIBRATE_VOICE", [
        "calibrate my voice", "enroll my voice", "learn my voice",
        "voice calibration", "train my voice", "verify my voice",
    ]),
    ("CLOSE_DELTA", [
        "close delta", "exit delta", "quit delta", "shutdown delta",
        "close yourself", "exit yourself", "stop listening", "turn off delta",
    ]),
    ("SHOW_DESKTOP", [
        "show desktop", "open desktop", "go to desktop", "minimize all",
        "minimize everything", "show my desktop", "clear the screen",
        "hide all windows", "minimize all windows",
    ]),
    ("VOLUME_UP", [
        "volume up", "increase volume", "turn it up", "louder",
        "raise the volume", "make it louder",
    ]),
    ("VOLUME_DOWN", [
        "volume down", "decrease volume", "turn it down", "quieter",
        "lower the volume", "make it quieter",
    ]),
    ("MUTE", [
        "mute", "mute audio", "mute sound", "turn off sound", "silence",
    ]),

    # === MESSAGING ===
    ("SEND_MESSAGE", [
        "send a message to john", "message prakhyat on whatsapp",
        "send whatsapp to john saying hello", "text john we will meet at 5",
        "tell john on telegram that i'll be late", "send email to john",
        "message sarah on whatsapp", "send a text to mom", "drop a message to boss",
        "ping john on telegram", "mail john saying hello", "write an email to prakash singh",
        "write an email to john", "write email to prakash", "draft email to sarah",
        "compose email to alex", "send email to prakash singh", "send an email to prakash",
    ]),

    # === BROWSER / WEB ===
    ("OPEN_EMAIL", [
        "open email", "open gmail", "open my email", "check email",
        "open email in chrome", "go to gmail", "check my inbox",
        "open other email", "open second email", "switch email account",
        "open work email", "open personal email", "read my email",
        "read my mails", "read emails", "check my mails", "read inbox",
    ]),
    ("OPEN_BROWSER", [
        "open browser", "launch browser", "start browser",
        "open whatsapp web", "open whatsapp on browser",
        "open onedrive on browser", "open netflix on browser", "open youtube on browser",
        "open web browser",
    ]),
    ("SEARCH_WEB", [
        "search for", "google", "look up", "search the web for",
        "find information about", "browse for",
    ]),
    ("OPEN_YOUTUBE", [
        "open youtube", "play youtube", "go to youtube",
    ]),

    # === MULTIMODAL SCREEN VISION & GROUNDING ===
    ("ANALYZE_SCREEN", [
        "look at my screen", "summarize my screen", "what is on my screen",
        "explain this pdf", "read chart on screen", "analyze screen",
        "look at screen", "explain screen", "what's on my screen",
    ]),
    ("VISUAL_CLICK", [
        "click the deploy button", "click submit button", "click search bar",
        "click on browser", "press submit button", "tap link on screen",
    ]),
    ("DEBUG_SCREEN", [
        "debug code error visible in vs code", "fix code error on screen",
        "find error in vs code", "debug error in vs code", "check vs code error",
    ]),

    # === FILE CLEANUP ===
    ("CLEANUP_TEMP", [
        "clean temp files", "delete temp files", "clear temporary files",
        "clean up my pc", "remove junk files", "delete cache",
        "clean junk", "free up space", "clean disk space",
    ]),
    ("FIND_DUPLICATES", [
        "find duplicate files", "find duplicates", "show duplicate files",
        "detect duplicates in downloads", "scan for duplicate files",
    ]),
    ("LARGE_FILES", [
        "find large files", "show largest files", "what files are taking up space",
        "find biggest files", "list large files on my pc", "what is taking space",
    ]),
    ("CLEAR_RECYCLE_BIN", [
        "clear recycle bin", "empty trash", "empty recycle bin",
        "delete from recycle bin",
    ]),
    ("FIND_OLD_FILES", [
        "find old files", "show files older than", "delete files older than",
        "find files not used in", "find unused files",
    ]),

    # === MEMORY / CONTEXT ===
    ("RECALL_MEMORY", [
        "what did i say earlier", "what did i ask last time", "remind me what i said",
        "recall our last conversation", "what did we talk about",
    ]),

    # === GENERAL / FALLBACK ===
    ("WEATHER", [
        "what's the weather", "weather today", "will it rain",
        "temperature today", "weather forecast",
    ]),
    ("TIME", [
        "what time is it", "current time", "tell me the time",
    ]),
    ("DATE", [
        "what's the date", "today's date", "what day is it",
    ]),
    ("JOKE", [
        "tell me a joke", "say something funny", "make me laugh",
    ]),
]


def _tokenize(text: str) -> List[str]:
    """Lowercase, strip punctuation, split into tokens."""
    return re.sub(r"[^\w\s]", " ", text.lower()).split()


def _tfidf_vector(tokens: List[str], vocab: Dict[str, int], idf: Dict[str, float]) -> List[float]:
    """Build a TF-IDF weighted vector for a list of tokens."""
    freq: Dict[str, int] = {}
    for t in tokens:
        freq[t] = freq.get(t, 0) + 1
    total = len(tokens) or 1
    vec = [0.0] * len(vocab)
    for t, cnt in freq.items():
        if t in vocab:
            tf = cnt / total
            vec[vocab[t]] = tf * idf.get(t, 1.0)
    return vec


def _cosine(a: List[float], b: List[float]) -> float:
    """Cosine similarity between two vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


class NLUEngine:
    """
    Lightweight TF-IDF cosine-similarity intent classifier + regex slot extractor.
    Runs in <5ms on CPU. No GPU, no cloud.
    """

    def __init__(self):
        self._build_index()
        logger.info("NLU Engine ready with %d intents.", len(INTENT_CORPUS))

    def _build_index(self):
        """Pre-compute TF-IDF vocabulary and per-intent centroid vectors."""
        # Collect all documents per intent
        self.intent_docs: Dict[str, List[List[str]]] = {}
        all_tokens_per_doc: List[List[str]] = []

        for intent_name, examples in INTENT_CORPUS:
            self.intent_docs[intent_name] = []
            for ex in examples:
                toks = _tokenize(ex)
                self.intent_docs[intent_name].append(toks)
                all_tokens_per_doc.append(toks)

        # Build vocabulary
        all_tokens: List[str] = [t for doc in all_tokens_per_doc for t in doc]
        vocab_set = sorted(set(all_tokens))
        self.vocab: Dict[str, int] = {t: i for i, t in enumerate(vocab_set)}
        N = len(all_tokens_per_doc)

        # Compute IDF
        self.idf: Dict[str, float] = {}
        for term in vocab_set:
            df = sum(1 for doc in all_tokens_per_doc if term in doc)
            self.idf[term] = math.log((N + 1) / (df + 1)) + 1.0

        # Build centroid vector per intent
        self.intent_vectors: Dict[str, List[float]] = {}
        for intent_name, docs in self.intent_docs.items():
            vectors = [_tfidf_vector(d, self.vocab, self.idf) for d in docs]
            dim = len(self.vocab)
            centroid = [sum(v[i] for v in vectors) / len(vectors) for i in range(dim)]
            self.intent_vectors[intent_name] = centroid

    def classify(self, text: str, threshold: float = 0.12) -> Optional[Intent]:
        """
        Classify text into an Intent with extracted slots.
        Returns None if confidence < threshold (fallback to plugin system).
        """
        if not text or not text.strip():
            return None

        tokens = _tokenize(text)
        query_vec = _tfidf_vector(tokens, self.vocab, self.idf)

        best_intent = None
        best_score = 0.0

        for intent_name, centroid in self.intent_vectors.items():
            score = _cosine(query_vec, centroid)
            if score > best_score:
                best_score = score
                best_intent = intent_name

        if best_intent is None or best_score < threshold:
            return None

        slots = self._extract_slots(text.lower(), best_intent)
        logger.debug("NLU: '%s' → %s (%.2f) slots=%s", text, best_intent, best_score, slots)
        return Intent(name=best_intent, confidence=best_score, slots=slots, raw_text=text)

    def _extract_slots(self, text: str, intent: str) -> Dict[str, Any]:
        """Extract structured slots from raw text based on intent."""
        slots: Dict[str, Any] = {}

        # ── SEND_MESSAGE slots ────────────────────────────────────────────────
        if intent == "SEND_MESSAGE":
            # "send message to John on WhatsApp saying Hello" / "write an email to Prakash Singh"
            contact_m = re.search(
                r"(?:message|text|send(?:\s+a\s+message|\s+an?\s+email)?(?:\s+to)?|write(?:\s+an?\s+email)?(?:\s+to)?|draft(?:\s+an?\s+email)?(?:\s+to)?|compose(?:\s+an?\s+email)?(?:\s+to)?|tell|ping|mail)\s+([a-z][a-z\s]+?)(?:\s+on\s+|\s+via\s+|\s+saying\s+|\s+that\s+|\s+about\s+|\s+regarding\s+|$)",
                text)
            if contact_m:
                slots["contact"] = contact_m.group(1).strip().title()

            platform_m = re.search(r"\b(whatsapp|telegram|email|mail|gmail|sms|text)\b", text)
            if platform_m or "email" in text or "mail" in text:
                p = platform_m.group(1) if platform_m else "email"
                slots["platform"] = "email" if p in ("mail", "gmail", "email") else p

            msg_m = re.search(r"(?:saying|that|message\s+saying|about|regarding|:\s*)(.+)$", text)
            if msg_m:
                slots["message"] = msg_m.group(1).strip()

        # ── CLOSE_ALL_EXCEPT slots ────────────────────────────────────────────
        elif intent == "CLOSE_ALL_EXCEPT":
            exc_m = re.search(
                r"(?:except|other\s+than|but|besides|excluding)\s+([a-z0-9,\s&]+?)(?:\s+and\s+|$)",
                text)
            if exc_m:
                raw = exc_m.group(1)
                parts = re.split(r",|\s+and\s+|\s*&\s*", raw)
                slots["exceptions"] = [p.strip() for p in parts if p.strip()]
            else:
                # Try to find after "except" broadly
                exc_m2 = re.search(r"(?:except|other than|but)\s+(.+)$", text)
                if exc_m2:
                    slots["exceptions"] = [exc_m2.group(1).strip()]

        # ── CLOSE_APP / OPEN_APP slots ────────────────────────────────────────
        elif intent in ("CLOSE_APP", "OPEN_APP"):
            app_m = re.search(
                r"(?:close|open|launch|start|stop|kill|terminate|exit)\s+(?:the\s+)?([a-z0-9\s]+?)(?:\s+app|\s+application|\s+browser|$)",
                text)
            if app_m:
                slots["app"] = app_m.group(1).strip()

        # ── CLEANUP / FILE slots ──────────────────────────────────────────────
        elif intent in ("CLEANUP_TEMP", "FIND_OLD_FILES"):
            folder_m = re.search(r"(?:in|from|inside)\s+([a-z0-9\\/:\s]+?)(?:\s+folder|$)", text)
            if folder_m:
                slots["folder"] = folder_m.group(1).strip()
            age_m = re.search(r"older\s+than\s+(\d+)\s*(day|week|month|year)", text)
            if age_m:
                num = int(age_m.group(1))
                unit = age_m.group(2)
                multipliers = {"day": 1, "week": 7, "month": 30, "year": 365}
                slots["age_days"] = num * multipliers.get(unit, 1)

        elif intent == "LARGE_FILES":
            folder_m = re.search(r"(?:in|from|inside)\s+([a-z0-9\\/:\s]+?)(?:\s+folder|$)", text)
            if folder_m:
                slots["folder"] = folder_m.group(1).strip()
            count_m = re.search(r"(?:top|show|list)\s+(\d+)", text)
            if count_m:
                slots["count"] = int(count_m.group(1))

        # ── OPEN_EMAIL slots ──────────────────────────────────────────────────
        elif intent == "OPEN_EMAIL":
            idx_m = re.search(r"(?:second|other|2nd|account\s+2|account\s+two)", text)
            slots["account_index"] = 1 if idx_m else 0

        # ── SEARCH_WEB slots ──────────────────────────────────────────────────
        elif intent == "SEARCH_WEB":
            q_m = re.search(r"(?:search(?:\s+for)?|google|look\s+up|find)\s+(.+)$", text)
            if q_m:
                slots["query"] = q_m.group(1).strip()

        return slots
