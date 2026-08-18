# plugins/complex_voice_plugin.py
"""
Complex Voice Command & Multi-Profile Email Automation Plugin for Delta AI Assistant.
Supports interactive voice disambiguation for opening specific Gmail accounts/Chrome profiles,
and executing complex multi-step voice workflows.
"""
import re
import webbrowser
import logging
from typing import Dict, Optional, Any

logger = logging.getLogger("complex_voice_plugin")

# Saved Email & Chrome Accounts Database
SAVED_EMAIL_PROFILES = {
    "personal": {
        "label": "Personal (prakhar2207@gmail.com)",
        "url": "https://mail.google.com/mail/u/0/#inbox",
        "keywords": ["personal", "private", "first", "prakhar", "one", "1"]
    },
    "work": {
        "label": "Work / Enterprise (work@company.com)",
        "url": "https://mail.google.com/mail/u/1/#inbox",
        "keywords": ["work", "office", "business", "company", "second", "two", "2"]
    }
}

# State machine for voice disambiguation
DISAMBIGUATION_STATE: Dict[str, Any] = {
    "active": False,
    "pending_action": None
}

def register(brain):
    """Register complex voice command handlers with DeltaBrain."""
    brain.register_keyword([
        "open email in chrome", "open email", "open my email", "open gmail",
        "check email", "launch email", "open chrome email"
    ], handle_open_email_command)

    brain.register_keyword([
        "open work email", "open office email", "work mail"
    ], lambda text: launch_specific_email("work"))

    brain.register_keyword([
        "open personal email", "my personal mail", "personal email"
    ], lambda text: launch_specific_email("personal"))

    # Register voice disambiguation response handler
    brain.add_handler(handle_disambiguation_response)


def handle_open_email_command(text: str) -> str:
    """Check if specific profile requested or initiate voice disambiguation."""
    text_lower = text.lower()
    
    # Check if specific profile already mentioned in the command
    for key, profile in SAVED_EMAIL_PROFILES.items():
        if any(kw in text_lower for kw in profile["keywords"]):
            return launch_specific_email(key)
            
    # If ambiguous, activate voice disambiguation prompt
    DISAMBIGUATION_STATE["active"] = True
    DISAMBIGUATION_STATE["pending_action"] = "open_email"
    
    return (
        "I found 2 saved email accounts in Chrome: "
        "Account 1 is your Personal email, and Account 2 is your Work email. "
        "Which account would you like me to open?"
    )


def handle_disambiguation_response(text: str) -> Optional[str]:
    """Handle follow-up voice response during an active disambiguation prompt."""
    if not DISAMBIGUATION_STATE["active"]:
        return None
        
    text_lower = text.lower()
    DISAMBIGUATION_STATE["active"] = False  # Reset state
    
    # Match user's follow-up voice response
    for key, profile in SAVED_EMAIL_PROFILES.items():
        if any(kw in text_lower for kw in profile["keywords"]):
            return launch_specific_email(key)
            
    # Fallback to default personal profile if unrecognized
    webbrowser.open(SAVED_EMAIL_PROFILES["personal"]["url"])
    return "Opening your primary email inbox in Chrome now."


def launch_specific_email(profile_key: str) -> str:
    """Launch Chrome directly into target Gmail profile."""
    if profile_key in SAVED_EMAIL_PROFILES:
        profile = SAVED_EMAIL_PROFILES[profile_key]
        webbrowser.open(profile["url"])
        return f"Opening your {profile['label']} in Chrome now."
    
    webbrowser.open(SAVED_EMAIL_PROFILES["personal"]["url"])
    return "Opening your primary Gmail inbox in Chrome."
