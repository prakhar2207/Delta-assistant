# plugins/app_plugin.py
import os
import subprocess
import logging

logger = logging.getLogger("delta_brain")

def register(brain):
    """Register app-opening functionality"""
    brain.register_keyword(["open", "launch", "start"], open_application)
    brain.register_keyword(["notepad", "text editor"], open_notepad)
    brain.register_keyword(["calculator", "calc"], open_calculator)
    brain.register_keyword(["browser", "chrome", "firefox", "web browser"], open_browser)

def open_application(text):
    """Handle open application requests"""
    text_lower = text.lower()
    
    if "notepad" in text_lower:
        return open_notepad(text)
    elif "calculator" in text_lower or "calc" in text_lower:
        return open_calculator(text)
    elif "browser" in text_lower or "chrome" in text_lower or "firefox" in text_lower:
        return open_browser(text)
    elif "open" in text_lower or "launch" in text_lower:
        return "I can open applications like Notepad, Calculator, or Browser. Try saying 'open notepad'."
    
    return None

def open_notepad(text):
    try:
        if os.name == 'nt':  # Windows
            subprocess.Popen(['notepad.exe'])
            return "Opening Notepad for you."
        else:  # Linux/Mac
            subprocess.Popen(['gedit'])
            return "Opening text editor for you."
    except Exception as e:
        logger.error(f"Failed to open notepad: {e}")
        return "Sorry, I couldn't open Notepad."

def open_calculator(text):
    try:
        if os.name == 'nt':  # Windows
            subprocess.Popen('calc.exe')
            return "Opening Calculator for you."
        else:  # Linux/Mac
            subprocess.Popen(['gnome-calculator'])
            return "Opening Calculator for you."
    except Exception as e:
        logger.error(f"Failed to open calculator: {e}")
        return "Sorry, I couldn't open Calculator."

def open_browser(text):
    try:
        if os.name == 'nt':  # Windows
            subprocess.Popen(['cmd', '/c', 'start', 'chrome.exe'])
            return "Opening web browser for you."
        else:  # Linux/Mac
            subprocess.Popen(['google-chrome'])
            return "Opening web browser for you."
    except Exception as e:
        logger.error(f"Failed to open browser: {e}")
        return "Sorry, I couldn't open the web browser."