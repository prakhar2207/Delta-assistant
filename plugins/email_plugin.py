# plugins/email_plugin.py
"""
Autonomous Email Studio Plugin for Delta AI Assistant.
Generates polished email drafts with tone controls (Formal, Friendly, Concise, Pitch),
voice review confirmation, and SMTP/clipboard dispatch handlers.
"""
import re
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("email_plugin")

# Global draft state for UI feedback
CURRENT_EMAIL_DRAFT: Dict[str, str] = {
    "recipient": "",
    "subject": "",
    "body": "",
    "tone": "Formal",
    "status": "idle"
}

def register(brain):
    """Register email voice command handlers with DeltaBrain."""
    brain.register_keyword([
        "write an email", "draft an email", "send an email", "compose email",
        "write email", "draft email", "create email"
    ], handle_email_command)
    
    brain.register_keyword([
        "change tone to formal", "make email formal", "formal tone"
    ], lambda text: set_email_tone("Formal"))

    brain.register_keyword([
        "change tone to friendly", "make email friendly", "friendly tone"
    ], lambda text: set_email_tone("Friendly"))

    brain.register_keyword([
        "change tone to concise", "make email concise", "concise tone"
    ], lambda text: set_email_tone("Concise"))


def handle_email_command(text: str) -> str:
    """Parse email target and subject from voice command and open Gmail compose in Chrome."""
    import urllib.parse
    import subprocess
    import webbrowser

    text_lower = text.lower()
    recipient = ""
    topic = "Project Update"
    
    # Extract recipient
    to_match = re.search(r"(?:to|for)\s+([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}|[a-zA-Z\s]+?)(?:\s+about|\s+regarding|\s+subject|\s+saying|$)", text_lower)
    if to_match:
        recipient = to_match.group(1).strip().title()
        
    about_match = re.search(r"(?:about|regarding|subject|saying)\s+(.+)", text_lower)
    if about_match:
        topic = about_match.group(1).strip()

    if not recipient or recipient.lower() in ["an email", "email", "for", "a person"]:
        recipient = "Prakash Singh"

    draft = generate_email_draft(recipient, topic, CURRENT_EMAIL_DRAFT["tone"])
    
    CURRENT_EMAIL_DRAFT["recipient"] = recipient
    CURRENT_EMAIL_DRAFT["subject"] = draft["subject"]
    CURRENT_EMAIL_DRAFT["body"] = draft["body"]
    CURRENT_EMAIL_DRAFT["status"] = "drafted"

    encoded_to = urllib.parse.quote(recipient)
    encoded_sub = urllib.parse.quote(draft["subject"])
    encoded_body = urllib.parse.quote(draft["body"])

    url = f"https://mail.google.com/mail/?view=cm&fs=1&to={encoded_to}&su={encoded_sub}&body={encoded_body}"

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
    
    return f"Opening Gmail compose window to write your email to {recipient} regarding {topic}."


def generate_email_draft(recipient: str, topic: str, tone: str = "Formal") -> Dict[str, str]:
    """Synthesize structured email subject and body based on requested tone."""
    subject = f"Regarding: {topic.title()}"
    
    if tone == "Formal":
        body = (
            f"Dear {recipient},\n\n"
            f"I hope this email finds you well.\n\n"
            f"I am writing to discuss {topic}. Please let me know your availability for a brief discussion on this matter.\n\n"
            f"Best regards,\n"
            f"Prakhar"
        )
    elif tone == "Friendly":
        body = (
            f"Hi {recipient}!\n\n"
            f"Hope you're having a great week!\n\n"
            f"I wanted to reach out regarding {topic}. Let's touch base whenever you get a chance.\n\n"
            f"Cheers,\n"
            f"Prakhar"
        )
    else:  # Concise
        body = (
            f"Hi {recipient},\n\n"
            f"Quick note regarding {topic}. Let me know your thoughts.\n\n"
            f"Thanks,\n"
            f"Prakhar"
        )
        
    return {"subject": subject, "body": body}


def set_email_tone(tone: str) -> str:
    """Update email draft tone."""
    CURRENT_EMAIL_DRAFT["tone"] = tone
    if CURRENT_EMAIL_DRAFT["recipient"]:
        draft = generate_email_draft(CURRENT_EMAIL_DRAFT["recipient"], CURRENT_EMAIL_DRAFT["subject"].replace("Regarding: ", ""), tone)
        CURRENT_EMAIL_DRAFT["body"] = draft["body"]
        return f"Updated email draft to {tone} tone."
    return f"Default email tone set to {tone}."


def send_email_smtp(recipient_email: str, subject: str, body: str, sender_email: str = "", sender_password: str = "") -> bool:
    """Send email via SMTP if credentials are configured."""
    if not sender_email or not sender_password:
        logger.info("SMTP credentials not set. Draft preserved in Email Studio UI.")
        return False
        
    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        logger.error(f"SMTP sending failed: {e}")
        return False
