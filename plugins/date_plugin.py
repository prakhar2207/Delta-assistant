# plugins/date_plugin.py
from datetime import date

# 1. Define the handler function
# This function does the actual work
def _handle_date(text: str) -> str:
    """Gets the current date."""
    today = date.today()
    # Format: e.g., "Sunday, November 9, 2025"
    return "Today's date is " + today.strftime("%A, %B %d, %Y")

# 2. Define the register function
# This is what the brain calls
def register(brain):
    """Register the date plugin."""
    keywords = [
        "date",
        "what's today's date",
        "what is the date"
    ]
    
    # Use the brain object to register the keywords
    # and link them to your handler function
    brain.register_keyword(keywords, _handle_date)