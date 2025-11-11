# plugins/advanced_commands.py
import webbrowser
import os

def register(brain):
    brain.register_keyword(["search", "google"], web_search)
    brain.register_keyword(["shutdown", "turn off"], shutdown_pc)
    brain.register_keyword(["youtube", "watch"], open_youtube)

def web_search(text):
    query = text.replace("search", "").replace("google", "").strip()
    if query:
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searching Google for {query}"
    return "What would you like me to search for?"

def shutdown_pc(text):
    return "I would need admin permissions to shutdown the computer."

def open_youtube(text):
    webbrowser.open("https://www.youtube.com")
    return "Opening YouTube for you!"