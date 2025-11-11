# plugins/help_plugin.py

# 1. Define the handler function
def _handle_help(text: str) -> str:
    """Explains what the assistant can do."""
    
    response = (
        "Here are some things I can do: "
        "You can ask me to open YouTube, Google, or any website. "
        "You can also ask me to 'search for' something. "
        "I can tell you the date and time, or roll a dice for you."
    )
    return response

# 2. Define the register function
def register(brain):
    """Register the help plugin."""
    
    keywords = [
        "what can you do",
        "help",
        "what are your skills",
        "abilities"
    ]
    brain.register_keyword(keywords, _handle_help)