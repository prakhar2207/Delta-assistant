# plugins/dice_plugin.py
import re
import random

# 1. Define the handler function
def _handle_dice_roll(text: str) -> str:
    """
    Rolls a die.
    Uses regex to find patterns like 'roll a d20' or 'roll d6'.
    """
    
    # Pattern: \d+ means "one or more digits"
    # We look for "d" followed by numbers
    match = re.search(r"d(\d+)", text)
    
    if match:
        try:
            # Get the number (e.g., "20")
            num_sides = int(match.group(1))
            if num_sides < 1:
                return "I can't roll a zero-sided die."
            
            # Roll the die
            roll = random.randint(1, num_sides)
            return f"You rolled a {roll}."
        
        except Exception:
            return "That's a bit too large for me to roll."
            
    # Fallback for "roll a dice"
    if "roll a dice" in text:
        roll = random.randint(1, 6)
        return f"You rolled a {roll}."
        
    return "I'm not sure what to roll."


# 2. Define the register function
def register(brain):
    """Register the dice plugin."""
    
    # We use register_regex to catch any phrase
    # containing "roll" and "d"
    
    # We could also just use keywords:
    # brain.register_keyword(["roll a dice", "roll d"], _handle_dice_roll)
    
    # But a regex is more flexible:
    # r"(roll).*(d\d+)" -> "roll a d20"
    # r"roll a dice"
    brain.register_regex(r"(roll).*(d\d+)|(roll a dice)", _handle_dice_roll, flags=re.IGNORECASE)