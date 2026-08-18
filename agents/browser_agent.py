# agents/browser_agent.py
"""
Sub-Agent 3: Smart Browser & Direct Chrome Email Automation Agent.
Launches Chrome directly into target Gmail/Email URLs, bypassing the profile selection window.
Now returns proper natural language strings (no more "True" responses).
"""
import re
import os
import webbrowser
import subprocess
import logging
from typing import Optional

logger = logging.getLogger("browser_agent")

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
]


class BrowserAgent:
    def __init__(self):
        self.chrome_exe = self._find_chrome()

    def _find_chrome(self) -> Optional[str]:
        for p in CHROME_PATHS:
            if os.path.exists(p):
                return p
        return None

    def process(self, text: str) -> Optional[str]:
        """Process browser & email voice commands."""
        t = text.lower().strip()

        # ── Direct Gmail / Read Emails ─────────────────────────────────────────
        if any(kw in t for kw in ["open email", "open gmail", "check email",
                                   "check gmail", "my email", "my inbox",
                                   "open my email", "go to email", "read my email",
                                   "read my mails", "read emails", "check my mails", "read inbox"]):
            return self._open_gmail(t)

        # ── Web Application Dictionary ────────────────────────────────────────
        WEB_APPS = {
            "whatsapp web": "https://web.whatsapp.com",
            "whatsapp": "https://web.whatsapp.com",
            "onedrive web": "https://onedrive.live.com",
            "onedrive": "https://onedrive.live.com",
            "netflix": "https://www.netflix.com",
            "youtube": "https://www.youtube.com",
            "gmail": "https://mail.google.com/mail/u/0/#inbox",
            "github": "https://github.com",
            "linkedin": "https://www.linkedin.com",
            "twitter": "https://x.com",
            "instagram": "https://www.instagram.com",
            "reddit": "https://www.reddit.com",
            "chatgpt": "https://chatgpt.com",
            "google": "https://www.google.com",
        }
        for name, url in WEB_APPS.items():
            if name in t:
                return self._open_url(url, name.title())

        # ── Open Browser / Chrome ─────────────────────────────────────────────
        if any(kw in t for kw in ["open chrome", "open browser", "launch chrome", "launch browser", "start chrome"]):
            return self._open_url("https://www.google.com", "Chrome")

        # ── Open Specific Website (Domain regex) ─────────────────────────────
        site_m = re.search(
            r"(?:open|go to|navigate to|visit|launch)\s+([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
            t)
        if site_m:
            site = site_m.group(1)
            url = site if site.startswith("http") else f"https://{site}"
            return self._open_url(url, site)

        # ── Google Search ─────────────────────────────────────────────────────
        search_m = re.search(r"(?:search(?:\s+for)?|google)\s+(.+)$", t)
        if search_m:
            query = search_m.group(1).strip()
            url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            return self._open_url(url, f'"{query}" on Google')

        return None

    def _open_gmail(self, text: str) -> str:
        """Open Gmail directly, choosing account index based on voice cues."""
        if any(kw in text for kw in ["work", "office", "business", "second",
                                      "other", "2nd", "account 2"]):
            url = "https://mail.google.com/mail/u/1/#inbox"
            label = "second Gmail account"
        else:
            url = "https://mail.google.com/mail/u/0/#inbox"
            label = "Gmail inbox"

        self._launch(url)
        return f"Opening your {label} directly in Chrome."

    def _open_url(self, url: str, label: str) -> str:
        """Open a URL in Chrome and return a confirmation string."""
        self._launch(url)
        return f"Opening {label} for you."

    def _launch(self, url: str):
        """Launch Chrome directly or fall back to default browser."""
        if self.chrome_exe:
            try:
                subprocess.Popen([self.chrome_exe, "--profile-directory=Default", url])
                return
            except Exception as e:
                logger.error(f"Direct Chrome launch failed: {e}")
        # Fallback
        webbrowser.open(url)
