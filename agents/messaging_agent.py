# agents/messaging_agent.py
"""
Sub-Agent 1: Communication & Multi-Platform Messaging Agent.
Handles voice messaging workflows across WhatsApp, Telegram, and Email.

Supports:
  - Single-utterance: "send a message to John on WhatsApp saying I'll be late"
  - Multi-turn: "send message to John" → "Which app?" → "WhatsApp" → confirmation
  - Direct structured send from NLU extracted slots (send_direct method)
"""
import re
import urllib.parse
import webbrowser
import logging
from typing import Optional

logger = logging.getLogger("messaging_agent")

PLATFORM_KEYWORDS = {
    "whatsapp": ["whatsapp", "whats app", "wa", "wapp"],
    "telegram":  ["telegram", "tg", "telgram"],
    "email":     ["email", "mail", "gmail", "e-mail"],
}


class MessagingAgent:
    def __init__(self):
        self._state = "idle"        # idle | awaiting_platform | awaiting_confirmation
        self._contact = ""
        self._message = ""
        self._platform = ""

    def has_pending_state(self) -> bool:
        """True if agent is mid-conversation (waiting for platform or confirmation)."""
        return self._state != "idle"

    def process(self, text: str) -> Optional[str]:
        """Process raw voice text for messaging intent."""
        t = text.lower().strip()

        # ── Mid-conversation states ───────────────────────────────────────────
        if self._state == "awaiting_platform":
            return self._handle_platform_response(t)
        if self._state == "awaiting_confirmation":
            return self._handle_confirmation(t)

        # ── Detect messaging intent ───────────────────────────────────────────
        patterns = [
            r"(?:write|send|draft|compose)(?:\s+an?)?\s+email\s+to\s+([a-zA-Z\s]+?)(?:\s+saying|\s+that|\s+about|\s+regarding|\s*[:,]|$)\s*(.*)",
            r"(?:send(?:\s+a)?\s+message\s+to|message|text|ping|tell|inform)\s+([a-z][a-z\s]+?)(?:\s+on\s+(?:whatsapp|telegram|email|mail))?(?:\s+saying|\s+that\s+(?:i(?:'ll)?|we)|\s*[:,])\s+(.+)",
            r"(?:whatsapp|telegram|mail|email)\s+([a-z][a-z\s]+?)\s+(?:saying|that)\s+(.+)",
        ]

        for pat in patterns:
            m = re.search(pat, t)
            if m:
                contact = m.group(1).strip().title()
                message = m.group(2).strip() if len(m.groups()) > 1 and m.group(2) else ""
                
                # Check if it's an email command
                is_email = "email" in t or "mail" in t
                platform = "email" if is_email else self._detect_platform(t)

                self._contact = contact
                self._message = message
                self._platform = platform or ""

                if platform:
                    return self._dispatch(contact, message, platform)
                else:
                    self._state = "awaiting_platform"
                    return (
                        f"Got it. I'll message {contact}: \"{message or 'Hello'}\". "
                        "Which app should I use — WhatsApp, Telegram, or Email?"
                    )

        return None

    def send_direct(self, contact: str, message: str, platform: Optional[str] = None) -> Optional[str]:
        """
        Called by MasterAgent when NLU has already extracted all slots.
        Skips multi-turn prompts if platform is known.
        """
        self._contact = contact
        self._message = message
        self._platform = platform or ""

        if platform:
            return self._dispatch(contact, message, platform)
        else:
            self._state = "awaiting_platform"
            return (
                f"Ready to message {contact}: \"{message or 'Hello'}\". "
                "Which app — WhatsApp, Telegram, or Email?"
            )

    def _detect_platform(self, text: str) -> Optional[str]:
        for platform, keywords in PLATFORM_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                return platform
        return None

    def _handle_platform_response(self, text: str) -> str:
        platform = self._detect_platform(text)
        if not platform:
            if any(w in text for w in ["first", "one", "1", "default"]):
                platform = "whatsapp"
            else:
                return "Sorry, I didn't catch which app. Please say WhatsApp, Telegram, or Email."

        self._platform = platform
        return self._dispatch(self._contact, self._message, platform)

    def _handle_confirmation(self, text: str) -> str:
        self._state = "idle"
        if any(w in text for w in ["yes", "yeah", "yep", "send", "confirm", "ok", "okay", "sure", "do it", "go ahead"]):
            return f"Message sent to {self._contact} via {self._platform.title()}!"
        else:
            return "Message cancelled. No message was sent."

    def _dispatch(self, contact: str, message: str, platform: str) -> str:
        """Open the platform with the message pre-filled."""
        import os
        import subprocess

        encoded_msg = urllib.parse.quote(message)

        if platform == "whatsapp":
            webbrowser.open(f"https://web.whatsapp.com/send?text={encoded_msg}")
            self._state = "awaiting_confirmation"
            return f"Opening WhatsApp with your message for {contact}. Say yes to confirm sending, or no to cancel."

        elif platform == "telegram":
            webbrowser.open(f"https://web.telegram.org/k/#?text={encoded_msg}")
            self._state = "awaiting_confirmation"
            return f"Opening Telegram with your message for {contact}. Say yes to confirm, or no to cancel."

        else:  # email
            encoded_contact = urllib.parse.quote(contact)
            msg_body = message if message else f"Hi {contact},\n\nHope this email finds you well.\n\nBest regards,\nPrakhar"
            encoded_body = urllib.parse.quote(msg_body)
            encoded_sub = urllib.parse.quote(f"Message for {contact}")

            url = f"https://mail.google.com/mail/?view=cm&fs=1&to={encoded_contact}&su={encoded_sub}&body={encoded_body}"

            chrome_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
            ]
            launched = False
            for cp in chrome_paths:
                if os.path.exists(cp):
                    try:
                        subprocess.Popen([cp, "--profile-directory=Default", url])
                        launched = True
                        break
                    except Exception:
                        pass
            if not launched:
                webbrowser.open(url)

            self._state = "idle"
            return f"Opening Gmail compose window to write your email to {contact}."
